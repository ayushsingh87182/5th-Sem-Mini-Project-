from utils.topology import topology_svg
from api.mock_data import store

def test_topology_svg_contains_all_node_labels():
    svg = topology_svg(store.topology())
    for label in ("PE-1", "P-1", "PE-2", "CE-BRANCH1", "CE-BRANCH2", "CE-HUB", "CE-DC"):
        assert label in svg
