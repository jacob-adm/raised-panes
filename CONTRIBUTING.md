# Contributing

## Tests

From a clone, on macOS:

```sh
python3 -m venv .venv
.venv/bin/pip install -e .
.venv/bin/python -m unittest discover -s tests
```

The suite checks the rule for which pane gets which card, the contrast of the colours, the drawn
cards, the commands and the documentation. It does not start iTerm2 or change its settings, so try
a change to the helper or the installer in iTerm2 as well. Quitting iTerm2 ends the programs
running in it.

## Contributing

Changes reach `main` only through pull requests.

1. Fork the repository and create a branch.
2. Make the change with a test that fails without it, then run the tests.
3. Open a pull request against `main`. CI runs the tests on macOS with Python 3.10 and 3.13 and
   builds the package.
