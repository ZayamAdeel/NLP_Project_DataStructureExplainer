from dsa_explainer.voice import align, speak_text


def test_align_is_whole_frames():
    for fps in (15, 24):
        d = align(2.013, fps)
        assert abs(d * fps - round(d * fps)) < 1e-6 and d >= 2.013


def test_speak_text_reads_labels_not_articles():
    t = speak_text("A queue holds A, B and C.")
    assert t.startswith("A queue") and "ay," in t and "bee" in t and "see" in t
