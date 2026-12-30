"""One setting at the top level of a .claude/settings.json, set or taken out in its text with every other byte left as it is (bernstein's Request 163)."""

import json

import pytest

from bernstein import hook

KEY = "bashOutputMaxChars"


def change(*given):
    from bernstein import claudesettings
    return claudesettings.change(*given)


def value_of(*given):
    from bernstein import claudesettings
    return claudesettings.value_of(*given)


TWO = '{\n  "env": {\n    "A": "\\u00e9 é"\n  },\n  "hooks": {}\n}\n'


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("text, after", [
    (TWO, '{\n  "bashOutputMaxChars": 10000,' + TWO[1:]),
    ('{"hooks": {}}', '{"bashOutputMaxChars": 10000, "hooks": {}}'),
    ('\n{\r\n\t"a" : [1, {"bashOutputMaxChars": 5}]\r\n}\r\n', '\n{\r\n\t"bashOutputMaxChars": 10000,\r\n\t"a" : [1, {"bashOutputMaxChars": 5}]\r\n}\r\n')])
def test_a_setting_that_is_not_there_goes_in_first_and_comes_out_again_byte_for_byte(text, after):
    changed = change(text, KEY, 10000)
    assert changed.text == after and (changed.was, changed.now) == (None, '"bashOutputMaxChars": 10000')
    assert json.loads(after) == dict(json.loads(text), **{KEY: 10000})
    back = change(after, KEY, None)
    assert back.text == text and (back.was, back.now) == ('"bashOutputMaxChars": 10000', None)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("text, after", [("{}", '{\n  "bashOutputMaxChars": 10000\n}'), (" {\n}\n", ' {\n  "bashOutputMaxChars": 10000\n}\n')])
def test_an_empty_object_is_given_its_first_setting(text, after):
    assert change(text, KEY, 10000).text == after
    assert json.loads(change(after, KEY, None).text) == {}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("text, after, without", [
    ('{"a": 1, "bashOutputMaxChars" : 30000, "b": 2}', '{"a": 1, "bashOutputMaxChars" : 10000, "b": 2}', '{"a": 1, "b": 2}'),
    ('{\n  "a": 1,\n  "bashOutputMaxChars": "x, }"\n}\n', '{\n  "a": 1,\n  "bashOutputMaxChars": 10000\n}\n', '{\n  "a": 1\n}\n')])
def test_one_that_is_there_is_changed_where_it_is_and_taken_out_with_its_comma(text, after, without):
    changed = change(text, KEY, 10000)
    assert changed.text == after and changed.was.startswith('"bashOutputMaxChars"')
    assert change(text, KEY, None).text == without


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("text, value", [('{"bashOutputMaxChars": 10000}', 10000), ('{"a": 1}', None), ("{}", None)])
def test_nothing_is_changed_where_it_is_so_already(text, value):
    assert change(text, KEY, value) is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("other", ['"10000"', "10000.0", "true"])
def test_the_same_figure_in_another_form_is_not_the_same(other):
    assert change('{"bashOutputMaxChars": ' + other + "}", KEY, 10000).text == '{"bashOutputMaxChars": 10000}'


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("text, why", [
    ("", "it is not valid JSON"), ("{'a': 1}", "it is not valid JSON"), ('{"a": 1} x', "it is not valid JSON"), ("[1]", "it is not a JSON object"),
    ('{"bashOutputMaxChars": 1, "bashOutputMaxChars": 2}', "it names bashOutputMaxChars twice")])
def test_what_is_no_settings_file_is_refused(text, why):
    with pytest.raises(hook.NotSettings) as refused:
        change(text, KEY, 10000)
    assert str(refused.value) == why


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("given, value", [("4000", 4000), ("128000", 128000), ("10000", 10000), ("", None)])
def test_a_value_within_the_bounds_or_none(given, value):
    assert value_of(KEY, given) == value


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("given", ["3999", "128001", "1", "lots", "10,000", "1e4", "-10000", "+10000", "010000", "10000.0", "10 000", "١٠٠٠٠", "true"])
def test_any_other_value_is_refused_with_what_it_may_be(given):
    with pytest.raises(ValueError) as refused:
        value_of(KEY, given)
    assert str(refused.value) == f"bashOutputMaxChars is a whole number from 4000 to 128000, or empty to take it out, not {given}"
