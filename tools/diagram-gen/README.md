# Declarative SVG Diagram Generator (`diagram-gen`)

Pure Python standard-library generator and linter for light/dark themed SVGs in the 14-repository kcenon ecosystem.

## Commands

Generate the master 14-repository ecosystem topology (`ecosystem-topology.svg` and `ecosystem-topology-dark.svg`):

```bash
python3 tools/diagram-gen/cli.py topology --master --out-dir docs/assets/diagrams
```

Generate a repository-highlighted topology SVG pair (`ecosystem-self.svg` and `ecosystem-self-dark.svg`):

```bash
python3 tools/diagram-gen/cli.py topology --repo container_system --out-dir ../container_system/docs/assets/diagrams
```

Render a declarative JSON specification (`layered`, `pipeline`, `state_machine`, `sequence`, `graph`, `memory_layout`):

```bash
python3 tools/diagram-gen/cli.py render path/to/spec.json --out-dir docs/assets/diagrams
```

Lint generated SVGs, light/dark pairs, Markdown references, and orphan files:

```bash
python3 tools/diagram-gen/cli.py lint .
```

Run tests:

```bash
python3 -m unittest discover -s tools/diagram-gen/tests
```
