# Troubleshooting

## `mcpgate` is not found

Activate the virtual environment or invoke the installed environment's binary directly:

```bash
. .venv/bin/activate
python3 -m pip show cain42-mcpgate-core
```

## YAML policy loading fails

Install the optional dependency:

```bash
python3 -m pip install 'cain42-mcpgate-core[yaml]'
```

## A request is denied

Run `mcpgate validate`, inspect the ordered rules, and remember that the first matching
rule wins. A missing match uses the policy default, which should normally be `deny`.
