import pytest
from lxml import etree

from optics_framework.common.error import ElementNotFound
from optics_framework.engines.drivers.appium_UI_helper import UIHelper


ANDROID_TREE = (
    '<hierarchy rotation="0">'
    '<android.widget.RadioButton text="Buy 101 devices" '
    'resource-id="com.app:id/buy_101" bounds="[0,0][200,50]"/>'
    "</hierarchy>"
)


def _helper(page_source: str) -> UIHelper:
    helper = UIHelper.__new__(UIHelper)
    helper.driver = None
    helper.tree = etree.ElementTree(etree.fromstring(page_source.encode("utf-8")))
    helper.root = helper.tree.getroot()
    helper.get_page_source = lambda: (page_source, "ts")
    return helper


@pytest.mark.parametrize("text, strict", [("Buy 102 devices", False), ("Buy 101 devices", True)], ids=["fuzzy when not strict", "exact when strict"])
def test_a_label_is_found_by_its_text(text, strict):
    result = _helper(ANDROID_TREE).get_locator_and_strategy(text, strict=strict)

    assert result is not None
    assert result["locator"] == "Buy 101 devices"


class TestGetLocatorAndStrategyUsingIndex:
    def test_fuzzy_candidate_rejected_when_strict(self):
        helper = _helper(ANDROID_TREE)

        with pytest.raises(ElementNotFound):
            helper.get_locator_and_strategy_using_index("Buy 102 devices", 0, strict=True)


SAME_TEXT_TREE = (
    '<hierarchy rotation="0">'
    '<android.widget.Button text="Add" content-desc="Add" bounds="[0,0][100,50]"/>'
    '<android.widget.Button text="Add" bounds="[0,60][100,110]"/>'
    "</hierarchy>"
)


class TestSeveralMatches:
    def test_a_node_matched_through_two_attributes_counts_once(self):
        result = _helper(SAME_TEXT_TREE).get_locator_and_strategy_using_index("Add", 0)

        assert result["count"] == 2
        assert result["occurrence"] == 1


NESTED_TREE = (
    '<hierarchy rotation="0">'
    "<android.widget.FrameLayout><android.widget.LinearLayout><android.widget.FrameLayout>"
    '<android.widget.TextView text="Open https://example.com" resource-id="com.app:id/link" bounds="[0,0][200,50]"/>'
    '<android.widget.TextView text="Open settings" resource-id="com.app:id/settings" bounds="[0,60][200,110]"/>'
    "</android.widget.FrameLayout></android.widget.LinearLayout></android.widget.FrameLayout>"
    "</hierarchy>"
)


class TestRelativeMatch:
    @pytest.mark.parametrize(
        "xpath",
        [
            "/hierarchy/android.widget.FrameLayout/android.widget.FrameLayout/android.widget.TextView[1]",
            '/android.widget.FrameLayout/android.widget.FrameLayout/android.widget.TextView[@text="Open https://example.com"]',
        ],
        ids=["inspector path", "slashes in a literal"],
    )
    def test_a_path_that_skips_a_wrapper_is_found(self, xpath):
        helper = _helper(NESTED_TREE)

        found, _ = helper.find_xpath(xpath)

        assert found is not None
        assert [node.get("resource-id") for node in helper.root.xpath(found)] == ["com.app:id/link"]

    def test_strict_mode_keeps_to_the_exact_path(self):
        xpath = "/hierarchy/android.widget.FrameLayout/android.widget.FrameLayout/android.widget.TextView[1]"

        assert _helper(NESTED_TREE).find_xpath(xpath, strict=True) == (None, None)

    def test_a_relative_path_is_valid_xpath_and_keeps_its_literals(self):
        relative = _helper(NESTED_TREE).make_relative(
            "/hierarchy/android.widget.FrameLayout/android.widget.LinearLayout"
            '/android.widget.TextView[@text="a//b/c"]'
        )

        assert relative == (
            "/hierarchy//android.widget.FrameLayout//android.widget.LinearLayout"
            '//android.widget.TextView[@text="a//b/c"]'
        )
