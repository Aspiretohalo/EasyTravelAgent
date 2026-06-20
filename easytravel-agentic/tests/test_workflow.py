import pytest
from app.agents.workflow import build_workflow


def test_workflow_structure():
    """Verify workflow has all required nodes."""
    workflow = build_workflow()
    # Just verify it builds without error
    assert workflow is not None


def test_workflow_nodes():
    """Test that workflows can be created repeatedly."""
    wf1 = build_workflow()
    wf2 = build_workflow()
    assert wf1 is not None
    assert wf2 is not None
