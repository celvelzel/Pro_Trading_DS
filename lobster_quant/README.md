# lobster-quant

The quantitative research core of the platform. It owns the market data
providers, the indicator, scoring, signal, risk, allocation and backtest
engines, the strategy manager and the local storage of the research state.
The API service, the agent tools and the compute worker all call into this
package; it calls nothing back.

## One import name

Every module of this package is imported as `lobster_quant.src.<module>`.
There is no second name for the same file. The directory `src` is a part of
the import path, not a package of its own, so `import src` is never correct
and the installed distribution does not offer it.

```python
from lobster_quant.src.core.scoring_engine import ScoringEngine
```

The repository root has to be on the Python path for that name to resolve.
The backend directory has to be on it as well, because the service imports
its own modules without the `backend` prefix. See `docs/architecture/runtime.md`
for the path set the deployment uses.

## Packaging

The distribution publishes that one name and nothing else. The wheel holds
the modules under `lobster_quant/src`, so installing it never puts a package
called `src` on the path. An editable install offers the same name: it points
at the repository, so a change to a module is visible without reinstalling.

```powershell
pip install -e ".[dev]"
```

The check that keeps it that way builds the wheel and looks inside it:

```powershell
python tools/ci/check_packaged_names.py
```

## Layout

| Directory | What lives there |
|---|---|
| `src/analysis` | Indicator, signal and backtest engines |
| `src/config` | Settings, scoring presets and the validation rules |
| `src/core` | The engines the API and the agent tools drive |
| `src/data` | Market data providers and the cache |
| `src/storage` | Local files for strategies, simulation and signal tracking |
| `src/ui` | The legacy Streamlit entry, kept for the old workflow |
| `src/utils` | Shared helpers |
| `tests` | The test suite of this package |

## Dependencies

`pyproject.toml` is the only place where the dependencies of this package are
declared. The service declares the ones it needs in `backend/requirements.txt`.
There is no second requirements file.

## Tests

From this directory:

```powershell
$env:PYTHONPATH = "."
python -m pytest tests -q
```

The packaging check runs from the repository root:

```powershell
python tools/ci/check_packaged_names.py
```
