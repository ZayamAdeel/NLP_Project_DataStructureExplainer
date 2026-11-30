from dsa_explainer.verifier.narration import check_narration, mentioned_values


def test_ignores_complexity_step_refs_and_articles():
    assert mentioned_values("A stack is O(1) at step 4.") == []


def test_flags_numbers_and_labels_not_in_state():
    assert check_narration("Push 7 onto B", {"7"}) == ["B"]
    assert check_narration("The size is 9", {"3"}) == ["9"]
    assert check_narration("Push 7 onto B", {"7", "B"}) == []
