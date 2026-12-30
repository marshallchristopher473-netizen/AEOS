#!/usr/bin/env python3
"""Tests for the AEOS revenue tools.

Run standalone:
    python3 tools/revenue/test_revenue_tools.py

Or under pytest:
    pytest tools/revenue/test_revenue_tools.py
"""

from __future__ import annotations

import datetime as dt
import inspect
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build_deck  # noqa: E402
import deck_visuals  # noqa: E402
import rate_report  # noqa: E402

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EXAMPLE_LOG = os.path.join(
    REPO_ROOT, "docs", "revenue", "evidence", "time-and-income-log.example.csv"
)
LIVE_LOG = os.path.join(
    REPO_ROOT, "docs", "revenue", "evidence", "time-and-income-log.csv"
)
SAMPLE_DECK = os.path.join(
    REPO_ROOT, "docs", "revenue", "portfolio", "parent-night-reading-sample.json"
)


def _write_log(rows: str) -> str:
    handle = tempfile.NamedTemporaryFile(
        "w", suffix=".csv", delete=False, encoding="utf-8"
    )
    handle.write("date,experiment,category,activity,hours,amount_usd,notes\n")
    handle.write(rows)
    handle.close()
    return handle.name


# --------------------------------------------------------------------------
# rate_report
# --------------------------------------------------------------------------


def test_effective_rate_counts_every_hour():
    """$650 earned over 10 hours is $65/hr, including acquisition and admin."""
    path = _write_log(
        "2026-11-01,deck_sprint,acquisition,Outreach,2,,\n"
        "2026-11-02,deck_sprint,delivery,Build,7,,\n"
        "2026-11-03,deck_sprint,admin,Invoice,1,,\n"
        "2026-11-04,deck_sprint,income,Paid in full,,650,\n"
    )
    totals = rate_report.summarize(rate_report.read_log(path))
    sprint = totals["deck_sprint"]
    assert sprint.total_hours == 10.0
    assert sprint.net_income == 650.0
    assert sprint.effective_rate == 65.0
    os.unlink(path)


def test_fees_reduce_net_income():
    """A 25% platform fee on $60 leaves $45, not $60."""
    path = _write_log(
        "2026-11-05,tutoring,delivery,Session,1,,\n"
        "2026-11-05,tutoring,income,Payment,,60,\n"
        "2026-11-05,tutoring,fee,Platform fee,,15,\n"
    )
    tutoring = rate_report.summarize(rate_report.read_log(path))["tutoring"]
    assert tutoring.income == 60.0
    assert tutoring.fees == 15.0
    assert tutoring.net_income == 45.0
    assert tutoring.effective_rate == 45.0
    os.unlink(path)


def test_preparation_time_lowers_the_rate():
    """An hour of prep per hour of tutoring halves the real rate."""
    path = _write_log(
        "2026-11-05,tutoring,delivery,Session,1,,\n"
        "2026-11-05,tutoring,delivery,Prep,1,,\n"
        "2026-11-05,tutoring,income,Payment,,60,\n"
    )
    tutoring = rate_report.summarize(rate_report.read_log(path))["tutoring"]
    assert tutoring.effective_rate == 30.0
    os.unlink(path)


def test_hours_without_income_report_no_rate_not_a_crash():
    path = _write_log("2026-11-01,ai_eval,admin,Application,1.25,,\n")
    totals = rate_report.summarize(rate_report.read_log(path))["ai_eval"]
    assert totals.total_hours == 1.25
    assert totals.net_income == 0.0
    assert totals.effective_rate == 0.0
    assert rate_report._rate_text(totals) == "$0.00/hr"
    assert rate_report._verdict(totals, 50.0) == "UNPAID"
    os.unlink(path)


def test_experiment_with_no_hours_has_no_rate():
    path = _write_log("2026-11-01,coverage_pay,income,Recovered pay,,180,\n")
    totals = rate_report.summarize(rate_report.read_log(path))["coverage_pay"]
    assert totals.effective_rate is None
    assert rate_report._rate_text(totals) == "n/a"
    os.unlink(path)


def test_weekly_hours_group_by_iso_week():
    path = _write_log(
        "2026-11-02,deck_sprint,delivery,Monday,2,,\n"
        "2026-11-04,deck_sprint,delivery,Wednesday,3,,\n"
        "2026-11-10,deck_sprint,delivery,Next Monday,1,,\n"
    )
    weeks = rate_report.weekly_hours(rate_report.read_log(path))
    assert len(weeks) == 2
    assert weeks[dt.date(2026, 11, 2).isocalendar()[:2]] == 5.0
    os.unlink(path)


def test_money_rows_are_excluded_from_hours():
    path = _write_log(
        "2026-11-01,deck_sprint,delivery,Build,4,,\n"
        "2026-11-02,deck_sprint,income,Deposit,,325,\n"
    )
    weeks = rate_report.weekly_hours(rate_report.read_log(path))
    assert sum(weeks.values()) == 4.0
    os.unlink(path)


def test_bad_category_is_rejected_with_a_clear_message():
    path = _write_log("2026-11-01,deck_sprint,misc,Something,1,,\n")
    try:
        rate_report.read_log(path)
    except rate_report.LogError as exc:
        assert "category" in str(exc)
        assert "line 2" in str(exc)
    else:
        raise AssertionError("expected LogError for an unknown category")
    os.unlink(path)


def test_negative_amount_is_rejected():
    path = _write_log("2026-11-01,tutoring,fee,Platform fee,,-15,\n")
    try:
        rate_report.read_log(path)
    except rate_report.LogError as exc:
        assert "negative" in str(exc)
    else:
        raise AssertionError("expected LogError for a negative amount")
    os.unlink(path)


def test_work_row_without_hours_is_rejected():
    path = _write_log("2026-11-01,deck_sprint,delivery,Build,,,forgot the hours\n")
    try:
        rate_report.read_log(path)
    except rate_report.LogError as exc:
        assert "hours" in str(exc)
    else:
        raise AssertionError("expected LogError for a work row with no hours")
    os.unlink(path)


def test_hours_on_a_money_row_are_rejected():
    """A mixed row would drop the hours and overstate the rate."""
    path = _write_log(
        "2026-11-05,tutoring,delivery,Session prep,1,,\n"
        "2026-11-05,tutoring,income,Session incl. the hour,1,60,\n"
    )
    try:
        rate_report.read_log(path)
    except rate_report.LogError as exc:
        assert "overstate the rate" in str(exc)
        assert "Split it" in str(exc)
    else:
        raise AssertionError("expected LogError for hours on an income row")
    os.unlink(path)


def test_money_on_a_work_row_is_rejected():
    path = _write_log("2026-11-05,tutoring,delivery,Session,1,60,\n")
    try:
        rate_report.read_log(path)
    except rate_report.LogError as exc:
        assert "would be ignored" in str(exc)
    else:
        raise AssertionError("expected LogError for an amount on a delivery row")
    os.unlink(path)


def test_the_split_rows_give_the_honest_rate():
    """The same two hours and $60, written correctly, report $30/hr not $60."""
    path = _write_log(
        "2026-11-05,tutoring,delivery,Session prep,1,,\n"
        "2026-11-05,tutoring,delivery,Session,1,,\n"
        "2026-11-05,tutoring,income,Session payment,,60,\n"
    )
    totals = rate_report.summarize(rate_report.read_log(path))["tutoring"]
    assert totals.total_hours == 2.0
    assert totals.effective_rate == 30.0
    os.unlink(path)


def test_unquoted_thousands_separator_is_rejected():
    """"$1,000" typed raw splits into two fields and reads as a $1 fee."""
    path = _write_log(
        "2026-11-01,deck_sprint,delivery,Build,20,,\n"
        "2026-11-02,deck_sprint,income,Paid,,1500,\n"
        "2026-11-02,deck_sprint,fee,Expense,,$1,000,processing expense\n"
    )
    try:
        rate_report.read_log(path)
    except rate_report.LogError as exc:
        assert "more values than there are columns" in str(exc)
        assert "must be quoted" in str(exc)
    else:
        raise AssertionError("expected LogError for a row with excess fields")
    os.unlink(path)


def test_a_quoted_thousands_separator_is_read_correctly():
    """The quoted form is supported, and gives the honest rate."""
    path = _write_log(
        "2026-11-01,deck_sprint,delivery,Build,20,,\n"
        "2026-11-02,deck_sprint,income,Paid,,1500,\n"
        '2026-11-02,deck_sprint,fee,Expense,,"$1,000",processing expense\n'
    )
    totals = rate_report.summarize(rate_report.read_log(path))["deck_sprint"]
    assert totals.fees == 1000.0
    assert totals.net_income == 500.0
    assert totals.effective_rate == 25.0
    os.unlink(path)


def test_infinite_amount_is_rejected():
    """inf income would report an infinite rate and a PASS verdict."""
    path = _write_log(
        "2026-11-05,tutoring,delivery,Session,1,,\n"
        "2026-11-05,tutoring,income,Payment,,Infinity,\n"
    )
    try:
        rate_report.read_log(path)
    except rate_report.LogError as exc:
        assert "not a finite number" in str(exc)
    else:
        raise AssertionError("expected LogError for an infinite amount")
    os.unlink(path)


def test_nan_hours_are_rejected():
    path = _write_log("2026-11-05,tutoring,delivery,Session,NaN,,\n")
    try:
        rate_report.read_log(path)
    except rate_report.LogError as exc:
        assert "not a finite number" in str(exc)
    else:
        raise AssertionError("expected LogError for nan hours")
    os.unlink(path)


def test_overflowing_float_is_rejected():
    """1e309 overflows to inf rather than raising in float()."""
    path = _write_log("2026-11-05,tutoring,income,Payment,,1e309,\n")
    try:
        rate_report.read_log(path)
    except rate_report.LogError as exc:
        assert "not a finite number" in str(exc)
    else:
        raise AssertionError("expected LogError for an overflowing amount")
    os.unlink(path)


def test_bad_date_is_rejected():
    path = _write_log("11/01/2026,deck_sprint,delivery,Build,1,,\n")
    try:
        rate_report.read_log(path)
    except rate_report.LogError as exc:
        assert "YYYY-MM-DD" in str(exc)
    else:
        raise AssertionError("expected LogError for a malformed date")
    os.unlink(path)


def test_blank_rows_are_skipped():
    path = _write_log("2026-11-01,deck_sprint,delivery,Build,1,,\n,,,,,,\n")
    assert len(rate_report.read_log(path)) == 1
    os.unlink(path)


def test_empty_live_log_parses_and_reports():
    """The committed log starts empty; the tool must handle that, not crash."""
    entries = rate_report.read_log(LIVE_LOG)
    assert entries == []
    report = "\n".join(rate_report.build_report(entries, 50.0, 4.0))
    assert "log is empty" in report


def test_example_log_produces_a_full_report():
    entries = rate_report.read_log(EXAMPLE_LOG)
    report = "\n".join(rate_report.build_report(entries, 50.0, 4.0))
    assert "deck_sprint" in report
    assert "Weekly load" in report
    totals = rate_report.summarize(entries)
    assert totals["deck_sprint"].net_income == 650.0
    assert totals["tutoring"].net_income == 45.0


def test_below_target_is_flagged():
    path = _write_log(
        "2026-11-01,deck_sprint,delivery,Build,25,,\n"
        "2026-11-02,deck_sprint,income,Paid,,650,\n"
    )
    entries = rate_report.read_log(path)
    report = "\n".join(rate_report.build_report(entries, 50.0, 4.0))
    assert "BELOW TARGET" in report
    assert "below the $50.00 target" in report
    os.unlink(path)


def test_over_capacity_week_is_flagged():
    path = _write_log("2026-11-02,deck_sprint,delivery,Long day,9,,\n")
    report = "\n".join(rate_report.build_report(rate_report.read_log(path), 50.0, 4.0))
    assert "OVER CAPACITY" in report
    os.unlink(path)


def test_acquisition_heavy_work_is_called_out():
    path = _write_log(
        "2026-11-01,deck_sprint,acquisition,Outreach,8,,\n"
        "2026-11-02,deck_sprint,delivery,Build,2,,\n"
        "2026-11-03,deck_sprint,income,Paid,,650,\n"
    )
    report = "\n".join(rate_report.build_report(rate_report.read_log(path), 50.0, 4.0))
    assert "Acquisition is 80% of all hours" in report
    os.unlink(path)


def test_missing_log_file_is_a_clean_error():
    try:
        rate_report.read_log("/nonexistent/path/to/log.csv")
    except rate_report.LogError as exc:
        assert "no log file" in str(exc)
    else:
        raise AssertionError("expected LogError for a missing file")


# --------------------------------------------------------------------------
# build_deck
# --------------------------------------------------------------------------


def _deck(**overrides) -> dict:
    deck = {
        "meta": {
            "title": "Test deck",
            "audience": "Parents of grade 7 students",
            "desired_action": "Start the routine this week",
            "attribution": "Written by the author",
        },
        "slides": [
            {
                "layout": "title",
                "title": "Test deck",
                "notes": "Open by naming the problem the room already has, in plain words.",
            },
            {
                "layout": "content",
                "title": "A point",
                "bullets": ["Four nights a week.", "Twelve minutes."],
                "notes": "Explain why four beats seven, and say that missed nights are expected.",
            },
        ],
    }
    deck.update(overrides)
    return deck


def _write_deck(deck: dict) -> str:
    handle = tempfile.NamedTemporaryFile(
        "w", suffix=".json", delete=False, encoding="utf-8"
    )
    json.dump(deck, handle)
    handle.close()
    return handle.name


def test_a_complete_deck_passes_with_no_problems():
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(_deck())))
    assert problems == []


def test_heading_without_body_is_blocking():
    """The audit's central finding: headings with nothing under them."""
    deck = _deck()
    deck["slides"][1]["bullets"] = []
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert any("no body content" in p for p in problems)


def test_missing_speaker_notes_are_blocking():
    deck = _deck()
    deck["slides"][1]["notes"] = ""
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert any("no speaker notes" in p for p in problems)


def test_overlong_slide_is_blocking():
    deck = _deck()
    deck["slides"][1]["bullets"] = ["word " * 45]
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert any("exceeds the 40-word limit" in p for p in problems)


def test_placeholders_are_blocking():
    deck = _deck()
    deck["slides"][1]["bullets"] = ["TODO: write this one"]
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert any("placeholder" in p for p in problems)


def test_unreplaced_bracket_is_blocking():
    deck = _deck()
    deck["slides"][1]["bullets"] = ["[CLIENT NAME]"]
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert any("unreplaced bracket" in p for p in problems)


def test_title_slide_needs_no_bullets():
    deck = _deck()
    assert "bullets" not in deck["slides"][0]
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert problems == []


def test_thin_notes_warn_but_do_not_block():
    deck = _deck()
    deck["slides"][1]["notes"] = "Say it."
    problems, warnings = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert problems == []
    assert any("would they let someone else deliver" in w for w in warnings)


def test_missing_attribution_warns():
    deck = _deck()
    deck["meta"]["attribution"] = ""
    _, warnings = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert any("attribution" in w for w in warnings)


def test_malformed_json_is_a_clean_error():
    handle = tempfile.NamedTemporaryFile(
        "w", suffix=".json", delete=False, encoding="utf-8"
    )
    handle.write("{not json")
    handle.close()
    try:
        build_deck.load_deck(handle.name)
    except build_deck.DeckError as exc:
        assert "not valid JSON" in str(exc)
    else:
        raise AssertionError("expected DeckError for malformed JSON")
    os.unlink(handle.name)


def test_deck_without_slides_is_a_clean_error():
    try:
        build_deck.load_deck(_write_deck({"meta": {}, "slides": []}))
    except build_deck.DeckError as exc:
        assert "non-empty 'slides' list" in str(exc)
    else:
        raise AssertionError("expected DeckError for an empty deck")


def test_many_short_bullets_overflow_and_are_blocking():
    """20 one-word bullets are 20 words, and run off the bottom of the slide."""
    deck = _deck()
    deck["slides"][1]["bullets"] = [f"Item{n}." for n in range(1, 21)]
    loaded = build_deck.load_deck(_write_deck(deck))
    assert build_deck._word_count(deck["slides"][1]["bullets"]) < build_deck.MAX_BODY_WORDS
    problems, _ = build_deck.check_deck(loaded)
    assert any("would overflow" in p for p in problems)


def test_bullets_that_fit_are_not_flagged_as_overflow():
    deck = _deck()
    deck["slides"][1]["bullets"] = ["Four nights a week.", "Twelve minutes."]
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert not any("overflow" in p for p in problems)


def test_wrapped_bullets_count_as_more_than_one_line():
    """A long bullet takes two lines, so fewer of them fit."""
    one_liner = "x" * 60
    two_liner = "x" * 130
    assert build_deck._estimated_body_points([two_liner]) > build_deck._estimated_body_points(
        [one_liner]
    )


def test_the_real_sample_deck_has_body_height_to_spare():
    """Guards the committed sample against a too-tight overflow estimate."""
    deck = build_deck.load_deck(SAMPLE_DECK)
    room = build_deck._body_room_points()
    for slide in deck["slides"]:
        if slide.get("layout") == "title":
            continue
        needed = build_deck._estimated_body_points(slide.get("bullets") or [])
        assert needed <= room, f"{slide['title']}: {needed:.0f}pt of {room:.0f}pt"


def test_placeholder_in_a_content_slide_title_is_blocking():
    """A heading reading [CLIENT NAME] ships as visibly as a bullet would."""
    deck = _deck()
    deck["slides"][1]["title"] = "[CLIENT NAME]"
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert any("title contains an unreplaced bracket" in p for p in problems)


def test_placeholder_in_a_title_slide_title_is_blocking():
    deck = _deck()
    deck["slides"][0]["title"] = "TODO: insert final client title"
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert any("title contains a placeholder" in p for p in problems)


def test_placeholder_in_a_subtitle_is_blocking():
    deck = _deck()
    deck["slides"][0]["subtitle"] = "TBD subtitle"
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert any("subtitle contains a placeholder" in p for p in problems)


def test_the_field_maps_match_what_the_renderer_actually_reads():
    """The guard reads write_pptx itself, so a new field cannot hide.

    An earlier version of this test walked RENDERED_TEXT_FIELDS and planted a
    placeholder in each entry. That could only ever confirm the map against
    itself: meta.presenter was rendered onto the title slide and scanned by
    nothing, and the test passed anyway. This reads the renderer's source and
    fails when it reads a field neither map nor the non-text set knows about.
    """
    source = inspect.getsource(build_deck.write_pptx)
    slide_fields = set(re.findall(r'slide_spec\.get\(\s*"([^"]+)"', source))
    meta_fields = set(re.findall(r'deck\[\s*"meta"\s*\]\.get\(\s*"([^"]+)"', source))

    assert slide_fields, "found no slide field reads; the pattern has drifted"
    assert meta_fields, "found no meta field reads; the pattern has drifted"

    unscanned_slide = slide_fields - set(build_deck.RENDERED_TEXT_FIELDS) - (
        build_deck.NON_TEXT_SLIDE_FIELDS
    )
    assert not unscanned_slide, (
        f"write_pptx renders slide field(s) {sorted(unscanned_slide)} that nothing "
        "scans for placeholders; add them to RENDERED_TEXT_FIELDS"
    )

    unscanned_meta = meta_fields - set(build_deck.RENDERED_META_FIELDS)
    assert not unscanned_meta, (
        f"write_pptx renders meta field(s) {sorted(unscanned_meta)} that nothing "
        "scans for placeholders; add them to RENDERED_META_FIELDS"
    )


def test_every_rendered_field_is_scanned_for_placeholders():
    """Planting a placeholder in each mapped field must block."""
    for field_name in build_deck.RENDERED_TEXT_FIELDS:
        deck = _deck()
        target = deck["slides"][0] if field_name == "subtitle" else deck["slides"][1]
        if field_name == "bullets":
            target["bullets"] = ["TODO: write this bullet"]
        else:
            target[field_name] = "TODO: finish this"
        problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
        assert any("placeholder" in p for p in problems), (
            f"a placeholder in slide field {field_name!r} was not blocked"
        )

    for field_name in build_deck.RENDERED_META_FIELDS:
        deck = _deck()
        deck["meta"][field_name] = "TODO: finish this"
        problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
        assert any("placeholder" in p for p in problems), (
            f"a placeholder in meta field {field_name!r} was not blocked"
        )


def test_placeholder_presenter_name_is_blocking():
    """meta.presenter is rendered onto the title slide."""
    deck = _deck()
    deck["meta"]["presenter"] = "[PRESENTER NAME]"
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert any("presenter name contains an unreplaced bracket" in p for p in problems)


def test_footnote_placeholder_is_reported_once():
    deck = _deck()
    deck["slides"][1]["footnote"] = "TODO: name the source"
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert len([p for p in problems if "placeholder" in p]) == 1


def test_placeholder_speaker_notes_are_blocking():
    """Section A bans placeholder notes, not only empty ones."""
    deck = _deck()
    deck["slides"][1]["notes"] = (
        "TODO: write the actual speaker notes for this slide before sending."
    )
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert any("speaker notes contains a placeholder" in p for p in problems)


def test_placeholder_notes_on_the_title_slide_are_blocking():
    deck = _deck()
    deck["slides"][0]["notes"] = "TBD before the run-through, fill this in properly."
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert any("speaker notes contains a placeholder" in p for p in problems)


def test_a_word_merely_containing_todo_is_not_a_placeholder():
    """'mastodon' holds 'todo'; a substring test would flag innocent prose."""
    deck = _deck()
    deck["slides"][1]["notes"] = (
        "Open with the mastodon example, then let them sit with it for a moment "
        "before you move on to the routine itself."
    )
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert problems == []


def test_bracket_embedded_in_a_sentence_is_blocking():
    """The shape a template field actually takes on a finished-looking slide."""
    deck = _deck()
    deck["slides"][1]["bullets"] = ["Welcome to [SCHOOL NAME]."]
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert any("unreplaced bracket" in p for p in problems)


def test_bracket_embedded_in_speaker_notes_is_blocking():
    deck = _deck()
    deck["slides"][1]["notes"] = (
        "Open by thanking [PRINCIPAL NAME] for the room, then move straight "
        "into the routine without a long preamble."
    )
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert any("unreplaced bracket" in p for p in problems)


def test_footnote_is_checked_for_placeholders():
    deck = _deck()
    deck["slides"][1]["footnote"] = "[SOURCE]"
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert any("unreplaced bracket" in p for p in problems)


def test_overlong_footnote_warns():
    deck = _deck()
    deck["slides"][1]["footnote"] = "word " * 30
    problems, warnings = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert problems == []
    assert any("footnote is 30 words" in w for w in warnings)


def test_footnote_does_not_count_toward_the_body_word_limit():
    deck = _deck()
    deck["slides"][1]["footnote"] = "word " * 20
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert not any("40-word limit" in p for p in problems)


def test_footnote_appears_in_the_markdown():
    deck = _deck()
    deck["slides"][1]["footnote"] = "Composite example."
    markdown = build_deck.render_markdown(build_deck.load_deck(_write_deck(deck)))
    assert "*Composite example.*" in markdown


def test_sample_deck_labels_the_classroom_example_on_the_slide():
    """The deck's own pre-ship requirement: composite label on the slide, not just notes."""
    deck = build_deck.load_deck(SAMPLE_DECK)
    marcus = next(s for s in deck["slides"] if "Marcus" in s.get("title", ""))
    assert "composite" in str(marcus.get("footnote") or "").lower()


def test_theme_defaults_fill_in():
    deck = build_deck.load_deck(_write_deck(_deck()))
    assert deck["theme"]["heading_font"] == build_deck.DEFAULT_THEME["heading_font"]


def test_markdown_contains_every_slide_and_its_notes():
    markdown = build_deck.render_markdown(build_deck.load_deck(_write_deck(_deck())))
    assert "Slide 1 — A point" in markdown
    assert "Speaker notes" in markdown
    assert "Four nights a week." in markdown


def test_the_real_sample_deck_passes_every_blocking_check():
    """The committed portfolio sample must be shippable, not a draft."""
    deck = build_deck.load_deck(SAMPLE_DECK)
    problems, _ = build_deck.check_deck(deck)
    assert problems == [], f"sample deck has blocking problems: {problems}"
    content = [s for s in deck["slides"] if s.get("layout") != "title"]
    assert len(content) == 6
    assert all(str(s.get("notes") or "").strip() for s in deck["slides"])


def test_sample_deck_builds_a_pptx_with_notes():
    deck = build_deck.load_deck(SAMPLE_DECK)
    try:
        from pptx import Presentation
    except ImportError:
        print("  (skipped pptx test: python-pptx not installed)")
        return
    with tempfile.TemporaryDirectory() as outdir:
        path = os.path.join(outdir, "sample.pptx")
        build_deck.write_pptx(deck, path)
        assert os.path.getsize(path) > 0
        built = Presentation(path)
        assert len(built.slides) == len(deck["slides"])
        for slide in built.slides:
            assert slide.notes_slide.notes_text_frame.text.strip()


# --------------------------------------------------------------------------
# deck_visuals
# --------------------------------------------------------------------------


def _flowchart(**overrides) -> dict:
    visual = {
        "type": "flowchart",
        "rows": [{"steps": [{"text": "Read aloud"}, {"text": "Read silently"}]}],
        "takeaway": "Four nights a week.",
    }
    visual.update(overrides)
    return visual


def _converge() -> dict:
    return {
        "type": "converge",
        "hub": "Start here",
        "inputs": {"label": "Notice", "tone": "watch", "items": ["One", "Two", "Three"]},
        "outputs": {"label": "Ask", "tone": "act", "items": ["Who?", "What?"]},
    }


def _mindmap(count: int = 4) -> dict:
    return {
        "type": "mindmap",
        "hub": "Pick one",
        "branches": [{"label": f"Way {n}", "text": "Say this"} for n in range(count)],
    }


def _visual_deck(visual) -> dict:
    deck = _deck()
    del deck["slides"][1]["bullets"]
    deck["slides"][1]["visual"] = visual
    return deck


def _visual_problems(visual) -> list[str]:
    deck = build_deck.load_deck(_write_deck(_visual_deck(visual)))
    return build_deck.check_deck(deck)[0]


def test_a_visual_counts_as_body_content():
    for visual in (_flowchart(), _converge(), _mindmap(3), _mindmap(4)):
        assert _visual_problems(visual) == [], visual["type"]


def test_visual_and_bullets_together_are_blocking():
    deck = _visual_deck(_flowchart())
    deck["slides"][1]["bullets"] = ["Four nights a week."]
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert any("both bullets and a visual" in p for p in problems)


def test_the_word_limit_applies_to_visuals():
    """A diagram is not a way around the 40-word rule."""
    steps = [{"text": "word " * 11}, {"text": "word " * 11}]
    visual = _flowchart(rows=[{"steps": steps}, {"steps": steps}])
    assert any("exceeds the 40-word limit" in p for p in _visual_problems(visual))


def test_placeholders_anywhere_in_a_visual_are_blocking():
    planted = [
        _flowchart(takeaway="TODO: the one thing"),
        _flowchart(rows=[{"label": "[ROW]", "steps": [{"text": "a"}, {"text": "b"}]}]),
        _flowchart(rows=[{"steps": [{"text": "a", "detail": "TBD"}, {"text": "b"}]}]),
        _flowchart(columns=[{"label": "[LEFT]"}, {"label": "Right"}]),
        dict(_mindmap(), hub="[TOPIC]"),
        dict(_converge(), outputs={"label": "Ask", "items": ["TODO: a question"]}),
    ]
    for visual in planted:
        assert any("visual contains" in p for p in _visual_problems(visual)), visual


def test_text_too_big_for_its_box_is_blocking():
    long_word = _flowchart(
        rows=[{"steps": [{"text": "x" * 60}, {"text": "b"}]}]
    )
    assert any("wider than its box" in p for p in _visual_problems(long_word))
    too_tall = _converge()
    too_tall["inputs"]["items"][0] = (
        "several words that keep on wrapping line after line until at last they "
        "spill out of the bottom of the box"
    )
    assert any("text needs" in p for p in _visual_problems(too_tall))


def test_a_title_that_would_wrap_into_a_visual_is_blocking():
    deck = _visual_deck(_flowchart())
    deck["slides"][1]["title"] = "A heading long enough that it has to wrap onto a second line"
    problems, _ = build_deck.check_deck(build_deck.load_deck(_write_deck(deck)))
    assert any("title wraps" in p for p in problems)


def test_malformed_visuals_are_blocking_not_a_crash():
    broken = [
        "just text",
        {"type": "pie"},
        {"type": "flowchart"},
        {"type": "flowchart", "rows": ["not a row"]},
        _flowchart(rows=[{"steps": [{"text": "only one"}]}]),
        _flowchart(rows=[{"steps": [{"text": "a"}, {"text": ""}]}]),
        _flowchart(rows=[{"tone": "loud", "steps": [{"text": "a"}, {"text": "b"}]}]),
        _flowchart(columns=[{"label": "one column for two steps"}]),
        {"type": "converge", "hub": "x", "inputs": [], "outputs": {}},
        _mindmap(2),
        _mindmap(5),
    ]
    for visual in broken:
        assert _visual_problems(visual), f"accepted {visual!r}"


def test_allow_incomplete_survives_a_malformed_visual():
    path = _write_deck(_visual_deck({"type": "pie"}))
    with tempfile.TemporaryDirectory() as outdir:
        assert build_deck.main([path, "--outdir", outdir, "--allow-incomplete"]) == 0


def test_nothing_in_a_visual_is_drawn_off_the_slide_or_overlapping():
    """Boxes stay on a 13.33 x 7.5 slide, clear of each other."""
    row = {"label": "Row", "steps": [{"text": "a"}] * 4}
    for visual in (
        _flowchart(), _flowchart(rows=[row] * 3), _converge(), _mindmap(3), _mindmap(4)
    ):
        nodes = deck_visuals.layout_visual(visual).nodes
        for node in nodes:
            assert node.left >= 0.5 and node.left + node.width <= 13.333 - 0.5, node
            assert node.top >= 1.5 and node.top + node.height <= 7.0, node
        for i, a in enumerate(nodes):
            for b in nodes[i + 1:]:
                apart = (
                    a.left + a.width <= b.left + 0.001
                    or b.left + b.width <= a.left + 0.001
                    or a.top + a.height <= b.top + 0.001
                    or b.top + b.height <= a.top + 0.001
                )
                assert apart, f"{visual['type']}: {a.name} overlaps {b.name}"


def test_visual_text_is_never_smaller_than_the_floor():
    """Section F: body text no smaller than 18pt, diagrams included."""
    deck = build_deck.load_deck(SAMPLE_DECK)
    visuals = [s["visual"] for s in deck["slides"] if s.get("visual")]
    for visual in visuals + [_flowchart(), _converge(), _mindmap(3), _mindmap(4)]:
        for node in deck_visuals.layout_visual(visual).nodes:
            for line in node.lines:
                assert line.size >= deck_visuals.MIN_VISUAL_FONT_PT, node.name


def test_visuals_reach_the_markdown_as_mermaid():
    deck = build_deck.load_deck(_write_deck(_visual_deck(_flowchart())))
    markdown = build_deck.render_markdown(deck)
    assert "```mermaid\nflowchart LR" in markdown
    assert "**Remember:** Four nights a week." in markdown
    deck = build_deck.load_deck(_write_deck(_visual_deck(_mindmap())))
    assert "```mermaid\nmindmap" in build_deck.render_markdown(deck)


def test_mermaid_keeps_labeled_rows_in_order():
    """Mermaid stacks unlinked groups as it likes, which put 'after' over 'before'."""
    steps = [{"text": "a"}, {"text": "b"}]
    lines = deck_visuals.render_mermaid(
        _flowchart(rows=[{"label": "Before", "steps": steps}, {"label": "After", "steps": steps}])
    )
    assert lines[1] == "flowchart TB"
    assert "  r1 ~~~ r2" in lines


def test_connectors_are_attached_so_a_moved_box_keeps_its_arrow():
    try:
        from pptx import Presentation
    except ImportError:
        print("  (skipped pptx test: python-pptx not installed)")
        return
    deck = build_deck.load_deck(SAMPLE_DECK)
    with tempfile.TemporaryDirectory() as outdir:
        path = os.path.join(outdir, "sample.pptx")
        build_deck.write_pptx(deck, path)
        connectors = [
            shape
            for slide in Presentation(path).slides
            for shape in slide.shapes
            if shape._element.tag.endswith("}cxnSp")
        ]
    assert connectors
    for connector in connectors:
        assert connector._element.xpath(".//a:stCxn"), connector.name
        assert connector._element.xpath(".//a:endCxn"), connector.name


def test_every_sample_slide_is_visual():
    deck = build_deck.load_deck(SAMPLE_DECK)
    assert all(slide.get("visual") for slide in deck["slides"])


def test_date_flag_names_the_output_file():
    path = _write_deck(_deck())
    stem = os.path.splitext(os.path.basename(path))[0]
    with tempfile.TemporaryDirectory() as outdir:
        code = build_deck.main(
            [path, "--outdir", outdir, "--markdown-only", "--date", "2026-12-29"]
        )
        assert code == 0
        assert os.listdir(outdir) == [f"{stem}-2026-12-29.md"]


def test_bad_date_flag_is_rejected():
    try:
        build_deck.main([SAMPLE_DECK, "--date", "Dec 29"])
    except SystemExit as exc:
        assert exc.code == 2
    else:
        raise AssertionError("expected a usage error for a malformed date")


def _run() -> int:
    tests = [
        (name, value)
        for name, value in sorted(globals().items())
        if name.startswith("test_") and callable(value)
    ]
    failures = []
    for name, test in tests:
        try:
            test()
            print(f"  pass  {name}")
        except Exception as exc:  # noqa: BLE001 - a test runner reports everything
            failures.append((name, exc))
            print(f"  FAIL  {name}: {exc}")
    print(f"\n{len(tests) - len(failures)}/{len(tests)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(_run())
