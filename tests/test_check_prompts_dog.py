import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from check_prompts import check_prompt  # noqa: E402


def _issues(prompt):
    return check_prompt("18030830", prompt, 1)


def test_seaman_ok():
    assert not _issues("Seaman, the Newfoundland dog, wades into the river.")


def test_described_stray_ok():
    assert not _issues("A gaunt, scrawny stray dog limps into camp.")


def test_bare_dog_flagged():
    assert "unqualified_dog" in _issues("The men feed the dog by the fire.")


def test_mixed_flagged():
    assert "seaman_mixed_with_other_dog" in _issues(
        "The Newfoundland dog watches a gaunt stray dog."
    )


def test_no_dog_ok():
    assert not _issues("Clark writes in his journal.")
