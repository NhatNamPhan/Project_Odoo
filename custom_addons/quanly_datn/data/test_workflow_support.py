"""Explicit workflow helpers for regression fixtures, never imported by the addon."""


def submitted_report(draft):
    """A fixture representing submitted work must use the student's submit action."""
    draft.action_nop_bao_cao()
    return draft
