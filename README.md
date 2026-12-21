## Setup

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) (on macOS,
`brew install uv`).

From the `flagpoint/` folder, create a Python 3.13 environment and install the package:

```sh
uv venv --python 3.13
uv pip install -r requirements.txt   # the tested versions
uv pip install -e '.[dev]'
```

Run the tests:

```sh
uv run pytest -q
```
