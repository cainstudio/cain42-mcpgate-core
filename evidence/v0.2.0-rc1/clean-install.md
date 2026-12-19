# Clean installation evidence

Both artifacts were installed into fresh Python virtual environments with no
local source checkout on `sys.path`.

Wheel:

```text
python3 -m venv /tmp/mcpgate-rc-wheel-env
/tmp/mcpgate-rc-wheel-env/bin/python -m pip install --no-cache-dir \
  cain42_mcpgate_core-0.2.0rc1-py3-none-any.whl
/tmp/mcpgate-rc-wheel-env/bin/mcpgate --version
mcpgate 0.2.0rc1
```

Source distribution:

```text
python3 -m venv /tmp/mcpgate-rc-sdist-env
/tmp/mcpgate-rc-sdist-env/bin/python -m pip install --no-cache-dir \
  cain42_mcpgate_core-0.2.0rc1.tar.gz
/tmp/mcpgate-rc-sdist-env/bin/mcpgate --version
mcpgate 0.2.0rc1
```

Functional smoke tests passed for an allowed workspace read and the three-case
default-deny demo.
