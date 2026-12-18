"""new-lobster --check-template's pure parts: the ways, what is left in a rendered file, and the report."""

import pytest

from bernstein import checktemplate


def test_there_are_34_ways_each_named_by_its_kind_and_what_applies():
    assert [w.name for w in checktemplate.ways()] == [
        "non-code", "non-code,public", "non-code,tickets", "non-code,public,tickets",
        "non-code,claws", "non-code,public,claws", "non-code,tickets,claws", "non-code,public,tickets,claws",
        "non-code,mac", "non-code,mac,public", "non-code,mac,tickets", "non-code,mac,public,tickets",
        "non-code,mac,claws", "non-code,mac,public,claws", "non-code,mac,tickets,claws",
        "non-code,mac,public,tickets,claws",
        "code", "code,public", "code,tickets", "code,public,tickets",
        "claw", "claw,public", "claw,tickets", "claw,public,tickets",
        "conductor-claw", "conductor-claw,public", "conductor-claw,tickets", "conductor-claw,public,tickets",
        "feeler", "feeler,claw", "feeler,claws", "feeler,mac", "feeler,mac,claw", "feeler,mac,claws"]


def test_a_way_says_which_half_it_renders_and_with_what():
    by_name = {w.name: w for w in checktemplate.ways()}
    w = by_name["non-code,public,tickets,claws"]
    assert (w.half, w.public, w.backlog, w.claws, w.lone, w.conductor) == (
        "non-code", True, True, ("first-tools", "second-tools"), False, False)
    assert (by_name["claw"].half, by_name["claw"].lone, by_name["claw"].conductor) == ("code", True, False)
    assert (by_name["conductor-claw,tickets"].conductor, by_name["conductor-claw,tickets"].backlog) == (True, True)
    assert by_name["code"].claws == () and not by_name["code"].lone
    assert [by_name[n].claws for n in ("feeler", "feeler,claw", "feeler,claws")] == [
        (), ("first-tools",), ("first-tools", "second-tools")]


def test_a_non_code_or_feeler_way_is_rendered_for_a_session_in_the_virtual_machine_and_again_for_one_on_the_mac():
    by_name = {w.name: w for w in checktemplate.ways()}
    on_the_mac = [name for name in by_name if "mac" in name.split(",")]
    assert len(on_the_mac) == 11 and all(by_name[name].session == "code" for name in on_the_mac)
    assert [name for name in on_the_mac if by_name[name].half == "feeler"] == [
        "feeler,mac", "feeler,mac,claw", "feeler,mac,claws"]
    for name in on_the_mac:
        other = by_name[name.replace(",mac", "")]
        assert other.session == "cowork" and other._replace(name=name, session="code") == by_name[name]
    assert {w.session for w in checktemplate.ways() if w.half == "code"} == {None}


def test_a_to_fill_gap_is_counted_and_is_not_a_leftover():
    text = "# Title\n\n{{to fill: the purpose}}\nand {{to fill: the brief}} here, {{to fill: more}}\n"
    assert checktemplate.gaps(text) == 3
    assert checktemplate.leftovers(text) == []
    assert checktemplate.gaps("no gap: {{TO FILL}} {to fill: x}\n") == 0


def test_any_other_double_brace_is_a_leftover_with_its_line_number_once_a_line():
    text = ("fine\nSee {{Name}} and {{other}} here\n{{to fill: ok}} but {{> sections/x.md}} is not\n"
            "{{ }}\nclosing }} alone is fine\n   {{indented}}   \n")
    assert checktemplate.leftovers(text) == [
        (2, "See {{Name}} and {{other}} here"), (3, "{{to fill: ok}} but {{> sections/x.md}} is not"),
        (4, "{{ }}"), (6, "{{indented}}")]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_report_lists_the_template_each_way_its_notes_and_faults_and_a_last_line():
    data = {"template": "/t/lobster", "version": "18 October 2026 (2)", "global_files": ["RULES.md", "inbox/README.md"],
            "faults": [],
            "ways": [{"way": "non-code", "files": 6, "to_fill": 1, "notes": [], "faults": []},
                     {"way": "code,public", "files": None, "to_fill": 0, "notes": [],
                      "faults": ["code/CLAUDE.md: the include sections/repo-public.md is not in common/"]},
                     {"way": "feeler", "files": 5, "to_fill": 2, "notes": ["does not get inbox/README.md"],
                      "faults": ["CLAUDE.md: {{ left in line 3: See {{Name}}", "another"]}]}
    assert checktemplate.text(data) == (
        "Template: /t/lobster\nVersion: 18 October 2026 (2)\nGlobal files: RULES.md, inbox/README.md\nBudget: none (the template has no common/budget)\n\n"
        "non-code: 6 files, 1 to fill\n"
        "code,public: cannot be rendered\n"
        "  fault: code/CLAUDE.md: the include sections/repo-public.md is not in common/\n"
        "feeler: 5 files, 2 to fill; does not get inbox/README.md\n"
        "  fault: CLAUDE.md: {{ left in line 3: See {{Name}}\n"
        "  fault: another\n\n"
        "3 ways: 3 faults in 2 ways.\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_clean_report_says_so_and_names_what_the_template_lacks():
    data = {"template": "/t", "version": "", "global_files": [], "faults": ["common/global-files: ../x is not a path inside a project"],
            "ways": [{"way": "feeler", "files": 1, "to_fill": 0, "notes": [], "faults": []}]}
    assert checktemplate.text(data) == (
        "Template: /t\nVersion: none (the template has no common/version)\nGlobal files: none\nBudget: none (the template has no common/budget)\n"
        "  fault: common/global-files: ../x is not a path inside a project\n\n"
        "feeler: 1 file, 0 to fill\n\n1 way: 1 fault in the template itself.\n")
    data["faults"] = []
    assert checktemplate.text(data).endswith("feeler: 1 file, 0 to fill\n\n1 way: all render clean.\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_report_gives_each_budgeted_file_s_size_the_always_read_total_and_the_files_over_budget():
    way = {"way": "code", "files": 3, "to_fill": 0, "notes": [], "faults": [], "always_read": 35100,
           "sizes": [{"file": "LOBSTER-RULES.md", "bytes": 31000, "cap": 30000, "over": True},
                     {"file": "START-HERE.txt", "bytes": 4000, "cap": 5000, "over": False}]}
    other = dict(way, way="claw")
    data = {"template": "/t", "version": "", "global_files": [], "faults": [], "budget": 2, "ways": [way]}
    assert checktemplate.text(data) == (
        "Template: /t\nVersion: none (the template has no common/version)\nGlobal files: none\n"
        "Budget: common/budget, 2 lines\n\n"
        "code: 3 files, 0 to fill\n"
        "  LOBSTER-RULES.md: 31000 bytes, over budget (30000)\n"
        "  START-HERE.txt: 4000 bytes (5000)\n"
        "  always read: 35100 bytes, about 8775 tokens (an estimate, 4 bytes a token)\n\n"
        "1 way: all render clean; 1 file over budget.\n")
    data["ways"] = [way, other]
    assert checktemplate.text(data).endswith("\n2 ways: all render clean; 1 file over budget.\n")
    other["sizes"] = [dict(other["sizes"][0], file="CLAUDE.md"), other["sizes"][1]]
    assert checktemplate.text(data).endswith("\n2 ways: all render clean; 2 files over budget.\n")
    data["faults"] = ["common/budget line 3: nope"]
    assert checktemplate.text(data).endswith("\n2 ways: 1 fault in the template itself; 2 files over budget.\n")
    way["sizes"] = [dict(way["sizes"][0], over=False)]
    other["sizes"] = []
    data["faults"] = []
    data["budget"] = 1
    assert "Budget: common/budget, 1 line\n" in checktemplate.text(data)
    assert checktemplate.text(data).endswith("\n2 ways: all render clean.\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_exit_code_is_6_when_a_file_is_over_budget_and_nothing_else_is_wrong_and_4_when_a_fault_is():
    ways = [{"way": "code", "faults": [], "sizes": [{"over": True}]}]
    assert checktemplate.exit_code({"faults": [], "ways": ways}) == 6
    assert checktemplate.exit_code({"faults": ["x"], "ways": ways}) == 4
    ways[0]["faults"] = ["y"]
    assert checktemplate.exit_code({"faults": [], "ways": ways}) == 4
    ways[0] = {"way": "code", "faults": [], "sizes": [{"over": False}]}
    assert checktemplate.exit_code({"faults": [], "ways": ways}) == 0
    assert checktemplate.exit_code({"faults": [], "ways": [{"way": "code", "faults": []}]}) == 0
