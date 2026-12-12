import json
import re

import pytest


FONTS = ["alpha@1.0.0", "beta@1.0.0", "delta@1.0.0", "gamma@1.0.0"]


@pytest.fixture
def contract(direct_deploy):
    return direct_deploy("contracts/glyph_weave.py", sdk_version="v0.2.16")


def supply(vm, values, status=200):
    vm.clear_mocks()
    for font, ranges in zip(FONTS, values):
        url = "https://cdn.jsdelivr.net/npm/@fontsource/" + font + "/unicode.json"
        vm.mock_web(re.escape(url), {"status": status, "body": json.dumps({"subset": ranges}).encode()})


def test_smallest_bundles_and_projection(direct_vm, contract, direct_bob):
    supply(direct_vm, ["U+41-42", "U+41", "U+42", "U+430"])
    with direct_vm.prank(direct_bob):
        result = contract.publish("BаA", FONTS[::-1])
    assert direct_vm.run_validator() is True
    assert result["coverage"] == ["3", "1", "2", "4"]
    assert result["single"] == {"minimum": 2, "optima": 1, "example": [FONTS[0], FONTS[3]],
                                "required": [FONTS[0], FONTS[3]], "gaps": []}
    assert result["resilient"]["minimum"] is None
    assert result["resilient"]["gaps"] == [0x430]
    assert contract.project(result["id"], "BA", 2)["required"] == FONTS[:3]
    assert contract.get(result["id"]) == result
    direct_vm.clear_mocks()
    assert contract.publish("AABа\n", FONTS) == result
    with direct_vm.expect_revert("Text contains points outside the snapshot"):
        contract.project(result["id"], "C", 1)


def test_exact_agreement_and_optimum_ties(direct_vm, contract):
    supply(direct_vm, ["u+004?", "U+41-42", "U+41-42", "U+41"])
    result = contract.publish("AB", FONTS)
    assert result["resilient"] == {"minimum": 2, "optima": 3, "example": FONTS[:2], "required": [], "gaps": []}
    supply(direct_vm, ["U+41,U+42", "U+41-42", "U+41-42", "U+41"])
    assert direct_vm.run_validator() is True
    supply(direct_vm, ["U+41,U+42", "U+41-42", "U+41-42", "U+42"])
    assert direct_vm.run_validator() is False  # Winners are unchanged, but the evidence differs.
    supply(direct_vm, ["U+41,U+42", "U+41-42", "U+41-42", "U+41"])
    forged = json.dumps({**result, "resilient": {**result["resilient"], "minimum": 1}})
    assert direct_vm.run_validator(leader_result=forged) is False


@pytest.mark.parametrize("ranges", ["U+42-41", "U+110000", "U+4??F", "U+41,"])
def test_bad_range_reverts(direct_vm, contract, ranges):
    supply(direct_vm, [ranges])
    with direct_vm.expect_revert("Invalid Fontsource metadata"):
        contract.publish("A", FONTS[:1])


def test_duplicate_family_and_unpinned_release(direct_vm, contract):
    for invalid in (["alpha@1.0.0", "alpha@1.0.1"], ["alpha@latest"], ["../alpha@1.0.0"]):
        with direct_vm.expect_revert("Use one exact release per Fontsource family"):
            contract.publish("A", invalid)
