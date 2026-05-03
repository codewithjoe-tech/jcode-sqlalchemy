# jcode-sqlalchemy

SQLAlchemy relationship and ForeignKey reference edges for [jcode](https://github.com/codewithjoe-tech/jcode).

## What it does

Detects SQLAlchemy ORM patterns and emits typed `references` edges — so blast radius queries show every model affected when you change a schema or relationship.

| Pattern | Edge emitted |
|---------|-------------|
| `relationship('Post')` / `relationship(Post)` | `references`: model → related model |
| `ForeignKey('posts.id')` | `references`: model → referenced table |

## Install

```bash
jcode add sqlalchemy
```

## How it works

Once installed, jcode auto-detects this plugin on any repo that has `sqlalchemy` in its `requirements.txt` or `pyproject.toml`. No configuration needed.

```python
# jcode sees this:
class Post(Base):
    author_id = Column(Integer, ForeignKey('users.id'))
    author = relationship('User', back_populates='posts')
    tags = relationship(Tag, secondary=post_tags)

# and emits:
# Post --[references]--> users  (from ForeignKey)
# Post --[references]--> User   (from relationship string)
# Post --[references]--> Tag    (from relationship class ref)
```

## Part of the jcode ecosystem

- [jcode](https://github.com/codewithjoe-tech/jcode) — core CLI and MCP server
- [jcode-registry](https://github.com/codewithjoe-tech/jcode-registry) — plugin registry

---

Made by [Joel Thomas](https://codewithjoe.in)

---

## License

MIT — free to use, modify, distribute, and build commercial products on top of. See [LICENSE](LICENSE).
