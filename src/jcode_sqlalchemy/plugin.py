"""
SQLAlchemy edge plugin for jcode.

Detects two patterns in Python files:

1. relationship('ModelName') / relationship(ModelName)
   → REFERENCES edge: caller class → referenced model
   Useful for blast-radius: change a model → find every relationship that points to it.

2. ForeignKey('table.column')
   → REFERENCES edge: caller class → referenced table/model
   Useful for blast-radius: change a table schema → find every FK that depends on it.
"""
from jcode.domain.models import Edge, Node, NodeId, NodeType
from jcode.storage.object_store import node_id_for

EDGE_REFERENCES = "references"

_HANDLED = frozenset({"relationship", "ForeignKey"})


def _text(ts_node, source: bytes) -> str:
    return source[ts_node.start_byte:ts_node.end_byte].decode("utf-8", errors="replace")


def _provisional(name: str, node_type: NodeType = NodeType.CLASS) -> Node:
    ph = Node(
        id=NodeId("0" * 64), node_type=node_type,
        name=name, title=name, file_path="<unresolved>",
        line_start=0, line_end=0,
    )
    return Node(
        id=node_id_for(ph), node_type=node_type,
        name=name, title=name, file_path="<unresolved>",
        line_start=0, line_end=0,
    )


def _first_arg(call_node, source: bytes) -> str | None:
    """Return the first meaningful argument as a string (identifier or quoted string)."""
    arg_list = next((c for c in call_node.children if c.type == "argument_list"), None)
    if arg_list is None:
        return None
    for child in arg_list.children:
        if child.type == "identifier":
            return _text(child, source)
        if child.type in ("string", "concatenated_string"):
            return _text(child, source).strip("\"'")
    return None


class SQLAlchemyPlugin:
    """Implements the jcode EdgePlugin protocol for SQLAlchemy."""

    @property
    def handled_names(self) -> frozenset:
        return _HANDLED

    def handle_call(self, call_node, source: bytes, caller: Node):
        fn_node = call_node.children[0] if call_node.children else None
        if fn_node is None:
            return [], []

        callee = _text(fn_node, source).split(".")[-1]

        if callee == "relationship":
            return self._handle_relationship(call_node, source, caller)
        if callee == "ForeignKey":
            return self._handle_foreignkey(call_node, source, caller)
        return [], []

    def _handle_relationship(self, call_node, source: bytes, caller: Node):
        """
        relationship('Post') or relationship(Post)
        → REFERENCES edge: caller → Post model
        """
        model_name = _first_arg(call_node, source)
        if not model_name or model_name in ("self", "cls"):
            return [], []
        # String refs like 'app.models.Post' → take last part
        model_name = model_name.split(".")[-1]
        prov = _provisional(model_name)
        return [prov], [Edge(
            source_id=caller.id, target_id=prov.id, edge_type=EDGE_REFERENCES,
        )]

    def _handle_foreignkey(self, call_node, source: bytes, caller: Node):
        """
        ForeignKey('users.id') → REFERENCES edge: caller → users (table/model)
        """
        raw = _first_arg(call_node, source)
        if not raw:
            return [], []
        # 'users.id' → 'users', 'users' → 'users'
        table_name = raw.split(".")[0].strip()
        if not table_name:
            return [], []
        prov = _provisional(table_name)
        return [prov], [Edge(
            source_id=caller.id, target_id=prov.id, edge_type=EDGE_REFERENCES,
        )]


def create() -> SQLAlchemyPlugin:
    return SQLAlchemyPlugin()
