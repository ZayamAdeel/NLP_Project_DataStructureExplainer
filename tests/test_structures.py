import pytest

from dsa_explainer.structures import OpError, normalize_initial as ni, simulate


def run(kind, ops, **init):
    return simulate(kind, ni(kind, **init), ops)


def test_stack_is_lifo():
    r = run("stack", [("push", ["5"]), ("push", ["8"]), ("pop", [])])
    assert r[-1].result == 8 and r[-1].facts["items"] == [5] and r[-1].facts["top"] == 5


def test_stack_pop_empty_is_illegal():
    with pytest.raises(OpError):
        run("stack", [("pop", [])])


def test_queue_is_fifo():
    r = run("queue", [("enqueue", ["A"]), ("enqueue", ["B"]), ("dequeue", [])])
    assert r[-1].result == "A" and r[-1].facts["front"] == "B"


def test_linked_list_ops():
    r = run("linked_list", [("insert_tail", ["10"]), ("insert_head", ["5"]), ("search", ["10"]),
                            ("delete", ["10"]), ("search", ["10"])])
    assert r[2].result is True and r[3].facts["items"] == [5] and r[4].result is False
    with pytest.raises(OpError):
        run("linked_list", [("delete", ["3"])])


def test_bst_inorder_is_sorted_and_height():
    r = run("bst", [("insert", [str(v)]) for v in (8, 3, 10, 1, 6, 14)] + [("inorder", [])])
    assert r[-1].result == [1, 3, 6, 8, 10, 14] and r[-1].facts["height"] == 3
    with pytest.raises(OpError):
        run("bst", [("insert", ["4"]), ("insert", ["4"])])


G = dict(nodes=list("ABCDEF"), edges=["A-B", "A-C", "B-D", "C-E", "D-F", "E-F"])


def test_bfs_and_dfs_orders():
    bfs = run("graph", [("start_bfs", ["A"])] + [("step", [])] * 6, **G)
    dfs = run("graph", [("start_dfs", ["A"])] + [("step", [])] * 6, **G)
    assert bfs[-1].facts["visited"] == list("ABCDEF") and bfs[-1].facts["done"]
    assert dfs[-1].facts["visited"] == list("ABDFEC") and dfs[-1].facts["done"]


def test_step_after_finish_is_illegal():
    with pytest.raises(OpError):
        run("graph", [("start_bfs", ["A"])] + [("step", [])] * 7, **G)


def test_bubble_sort_passes():
    r = run("sort", [("bubble_pass", [])] * 4, items=["5", "2", "9", "1", "7"])
    assert [x.result for x in r] == [3, 1, 1, 0]
    assert r[-1].facts["array"] == [1, 2, 5, 7, 9] and r[-1].facts["is_sorted"]
