# Gridworld starter

A small Python grid-world project built during class. The code contains skeletons
to complete and a supplied Pygame preview that works from the start.

## Get started

Fork this repository for your group, then clone your fork:

```sh
git clone https://github.com/YOUR-GROUP/YOUR-REPO.git
cd YOUR-REPO
```

Use Python 3.12 and [uv](https://docs.astral.sh/uv/getting-started/installation/).
Install the dependencies and open the preview:

```sh
uv sync --locked
uv run python -m gridworld.views.pygame_render
```

The preview displays a fixed map. Close it with Escape or the window close
button. The playable game is not implemented yet; unfinished methods raise
`NotImplementedError`.

When opening a pull request, select your group's fork as the base repository.

## Repository tour

| Path | What you will find |
| --- | --- |
| [`gridworld/models/`](gridworld/models/) | Skeletons for tiles, the level and the player. |
| [`gridworld/engine.py`](gridworld/engine.py) | Skeleton for game rules and the game loop. |
| [`gridworld/controllers/`](gridworld/controllers/) | Keyboard input sources and the controller that translates keys into actions. |
| [`gridworld/views/`](gridworld/views/) | Terminal rendering skeleton and supplied Pygame view. |
| [`gridworld/contracts.py`](gridworld/contracts.py) | Shared data formats and interfaces between components. |
| [`gridworld/__main__.py`](gridworld/__main__.py) | Command-line entry point, with rendering and level arguments already declared. |
| [`levels/n0.json`](levels/n0.json) | The starting map: terrain, player start and exit coordinates. |
| [`initial_state.json`](initial_state.json) | Example of the game state passed to a view. |
| [`pyproject.toml`](pyproject.toml), [`uv.lock`](uv.lock), [`.python-version`](.python-version) | Dependencies and Python version used by the project. |

The engine applies game rules, the controller translates input, and the views
show the resulting state.

`PygameRender`, `PygameInput` and `BashRender.refresh` are supplied. The Pygame
sprites are embedded, so no separate asset download is needed.

## Verify a contribution

From the repository root, with Python 3.12 and uv:

```sh
uv sync --locked
uv run python -m pytest -q
```

The tests use controlled input/rendering and fake LLM replies. No running game
server, graphical window or Ollama service is required.
Before merging a PR, review its changes and check the latest revision's results.
A previous green run does not validate a later commit. S3-05 configures required
checks and an approving review in GitHub. Until activation, we follow this rule
manually; README text alone does not block merging.

After S3 integration, pushes and pull requests run the full test suite. A
successful push to main may produce a `gridworld-<SHA>` Actions artifact; PRs do
not deliver it. `REVISION.txt` identifies the checked commit. This is an archive,
not a release tag or deployment. See the delivery instructions below when added.

## Check the code with Ruff

Ruff reads the source without running it. It reports undefined names (`F821`),
unused imports (`F401`) and unused local variables (`F841`):

```sh
uv run ruff check gridworld tests
```

The GitHub workflow runs this command before pytest. Ruff finds mistakes in code
that no test executes; pytest checks the game rules.

## Retrieve a delivery

The `delivery` job runs only after the `tests` job (Ruff and pytest) succeeds on a
push to `master`. It builds `gridworld-<SHA>.zip` with `scripts/build_archive.py`,
where `<SHA>` is the full identifier of the checked commit. Pull requests and other
branches are checked but never delivered.

1. In **Actions**, open the successful run of the push to `master`, then download
   the `gridworld-<SHA>` artifact under **Artifacts** (kept for 7 days; a signed-in
   account with access to the repository is required).
2. GitHub provides a ZIP containing the archive: extract both into a new folder.
3. Check that `REVISION.txt` contains the same SHA as the run's commit.
4. From the folder containing `pyproject.toml`, with Python 3.12 and uv:

```sh
uv sync --locked
uv run ruff check gridworld tests
uv run python -m pytest -q
uv run python -m gridworld --render terminal --level levels/n0.json
```

The archive contains the game, maps, scenarios, tests and locked dependencies.
It contains no virtual environment, cache or LLM weights. The
[browser renderer](https://davidbert.github.io/OutilsNumeriques/downloads/s2/web-renderer.zip)
and the [LLM setup](https://davidbert.github.io/OutilsNumeriques/s2/llm/) remain separate.
This is an Actions artifact, not a release, tag or deployment.

## Play in the browser with Docker (S5)

One Compose file starts the whole game: **browser → front → engine → ollama**.
Only the front publishes a port: <http://127.0.0.1:18080/>.

**Prerequisites:** Docker Desktop (or Docker Engine with Compose v2) running, and a clone of
this repository. The first start downloads the images (Python, Node, Ollama) and the model
weights, a few GB in total: allow time and a network connection.

**Map and route:** the engine opens `levels/sphinx.json`. Press the right arrow four times
(`east east east east`) to reach the sphinx in front of the exit, then answer its riddle.

### First start with the real model

```sh
docker volume create gridworld-s5-models
docker compose up -d ollama
docker compose exec ollama ollama list
# Only if the model is missing (the engine uses the model set in gridworld/llm_support.py):
docker compose exec ollama ollama pull qwen2.5:1.5b-instruct-q4_K_M
docker compose up -d --build
docker compose ps
docker compose logs --tail 20 engine ollama
```

If `ollama list` cannot connect yet, wait a few seconds and retry. The engine prepares a riddle
before opening its HTTP port, so the model must be present before `docker compose up -d --build`.
Open <http://127.0.0.1:18080/> and leave the **API connection** field empty.

### Quick check without a model (simulated sphinx)

```sh
docker volume create gridworld-s5-models
docker compose --env-file docker/smoke.env up -d --build engine front
uv run python tools/check_s5.py east east east east   # prints Victory!
docker compose --env-file docker/smoke.env down
```

CI runs the same check on every push.

### Stop and restart

```sh
docker compose down          # stops the game; the external volume keeps the weights
docker compose up -d         # restarts with the saved model, no new download
```

Intentional full removal of the weights, after `docker compose down`:
`docker volume rm gridworld-s5-models`. Ollama on its own: see [docker/ollama.md](docker/ollama.md).

## Contributors
Marie Portal
Eve 
Justin Tropis
Chloé Mañas
Oscar Schuler Ruiz
Mattis Pivetta
Marius Rorive


## Credits

Sprites: [Kenney Tiny Dungeon](https://kenney.nl/assets/tiny-dungeon), CC0.
