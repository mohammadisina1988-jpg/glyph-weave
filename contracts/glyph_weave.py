# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
import hashlib
import json
import re

from genlayer import *


CDN = "https://cdn.jsdelivr.net/npm/@fontsource/"
PACKAGE = re.compile(r"([a-z0-9]+(?:-[a-z0-9]+)*)@(?:0|[1-9][0-9]{0,3})(?:\.(?:0|[1-9][0-9]{0,3})){2}")
RANGE = re.compile(r"U\+([0-9A-F]{1,6})(?:-([0-9A-F]{1,6}))?")
WILDCARD = re.compile(r"U\+([0-9A-F]*)(\?+)")


def _points(text: str) -> list[int]:
    if len(text) > 1024:
        raise gl.vm.UserError("Text exceeds 1024 characters")
    points = sorted({ord(char) for char in text if char not in "\r\n\t"})
    if not 1 <= len(points) <= 96 or any(0xD800 <= point <= 0xDFFF for point in points):
        raise gl.vm.UserError("Expected 1 to 96 distinct Unicode scalar values")
    return points


def _packages(packages: list[str]) -> list[str]:
    if not 1 <= len(packages) <= 8:
        raise gl.vm.UserError("Expected 1 to 8 pinned font packages")
    families = set()
    for package in packages:
        match = PACKAGE.fullmatch(package) if len(package) <= 72 else None
        if match is None or match[1] in families:
            raise gl.vm.UserError("Use one exact release per Fontsource family")
        families.add(match[1])
    return sorted(packages)


def _interval(token: str) -> tuple[int, int]:
    token = token.strip().upper()
    match = RANGE.fullmatch(token)
    if match:
        lo, hi = int(match[1], 16), int(match[2] or match[1], 16)
    else:
        match = WILDCARD.fullmatch(token)
        if not match or len(match[1] + match[2]) > 6:
            raise ValueError("Invalid CSS unicode-range")
        lo = int(match[1] + "0" * len(match[2]), 16)
        hi = int(match[1] + "F" * len(match[2]), 16)
    if not 0 <= lo <= hi <= 0x10FFFF:
        raise ValueError("Invalid CSS unicode-range bounds")
    return lo, hi


def _coverage(package: str, points: list[int]) -> int:
    response = gl.nondet.web.get(CDN + package + "/unicode.json")
    if response.status != 200:
        raise gl.vm.UserError("Fontsource metadata unavailable: " + package)
    try:
        if len(response.body) > 320_000:
            raise ValueError("Metadata too large")
        data = json.loads(response.body.decode("utf-8"))
        if not isinstance(data, dict) or not 1 <= len(data) <= 256:
            raise ValueError("Expected subset declarations")
        intervals = []
        for ranges in data.values():
            if not isinstance(ranges, str):
                raise ValueError("Expected CSS unicode-range string")
            intervals.extend(_interval(token) for token in ranges.split(","))
        intervals.sort()
    except (ValueError, TypeError):
        raise gl.vm.UserError("Invalid Fontsource metadata: " + package)
    mask = 0
    index = 0
    for lo, hi in intervals:
        while index < len(points) and points[index] < lo:
            index += 1
        while index < len(points) and points[index] <= hi:
            mask |= 1 << index
            index += 1
        if index == len(points):
            break
    return mask


def _solve(fonts: list[str], points: list[int], masks: list[int], copies: int) -> dict:
    gaps = [point for i, point in enumerate(points) if sum((mask >> i) & 1 for mask in masks) < copies]
    if gaps:
        return {"minimum": None, "optima": 0, "example": [], "required": [], "gaps": gaps}

    target = (1 << len(points)) - 1
    best = len(fonts) + 1
    count = common = 0
    example = []
    for bundle in range(1, 1 << len(fonts)):
        size = bundle.bit_count()
        if size > best:
            continue
        once = twice = 0
        chosen = []
        for i, mask in enumerate(masks):
            if bundle & (1 << i):
                twice |= once & mask
                once |= mask
                chosen.append(fonts[i])
        supported = once if copies == 1 else twice
        if supported != target:
            continue
        if size < best:
            best, count, common, example = size, 1, bundle, chosen
        else:
            count += 1
            common &= bundle
            example = min(example, chosen)
    return {"minimum": best, "optima": count, "example": example,
            "required": [font for i, font in enumerate(fonts) if common & (1 << i)], "gaps": []}


class GlyphWeave(gl.Contract):
    snapshots: TreeMap[str, str]

    def __init__(self):
        pass

    @gl.public.write
    def publish(self, text: str, packages: list[str]) -> dict:
        points = _points(text)
        fonts = _packages(packages)
        request = json.dumps([fonts, points], separators=(",", ":"))
        key = hashlib.sha256(request.encode()).hexdigest()
        if key in self.snapshots:
            return json.loads(self.snapshots[key])

        def observe():
            masks = [_coverage(font, points) for font in fonts]
            return json.dumps({"id": key, "fonts": fonts, "points": points,
                               "coverage": [format(mask, "x") for mask in masks],
                               "single": _solve(fonts, points, masks, 1),
                               "resilient": _solve(fonts, points, masks, 2)})

        def validator(leader):
            if not isinstance(leader, gl.vm.Return):
                return False
            try:
                return leader.calldata == observe()
            except gl.vm.UserError:
                return False

        snapshot = gl.vm.run_nondet_unsafe(observe, validator)
        self.snapshots[key] = snapshot
        return json.loads(snapshot)

    @gl.public.view
    def get(self, key: str) -> dict | None:
        if key not in self.snapshots:
            return None
        return json.loads(self.snapshots[key])

    @gl.public.view
    def project(self, key: str, text: str, copies: u8) -> dict:
        snapshot = self.get(key)
        if snapshot is None or copies not in (1, 2):
            raise gl.vm.UserError("Expected a published ID and one or two copies")
        points = _points(text)
        indices = {point: i for i, point in enumerate(snapshot["points"])}
        if any(point not in indices for point in points):
            raise gl.vm.UserError("Text contains points outside the snapshot")
        originals = [int(mask, 16) for mask in snapshot["coverage"]]
        masks = [sum(((mask >> indices[point]) & 1) << i for i, point in enumerate(points)) for mask in originals]
        return _solve(snapshot["fonts"], points, masks, copies)
