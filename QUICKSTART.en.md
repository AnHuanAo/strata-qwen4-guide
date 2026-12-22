# Strata × Qwen4 quick start

[中文主页](README.md) · [Preset definitions](profiles.json) · [Synthetic results](results/) · [Lab notes](lab/README.md)

This independent guide targets Qwen4-35B-A3B UD-IQ4_XS on a single local Strata server. Install [Strata Terminal](https://github.com/Niko1221/Strata/blob/423943b60bfdeb528a0eed41f30a4675ba96dafd/docs/AI_SETUP.md) first. No model files are included.

## Start at 32K

For a separate Qwen4 MoE NVFP4 backend, see [Extensa setup and three short requests on an 8 GB RTX 5060 Laptop GPU](docs/extensa.md) (Chinese). The commands below target Strata only.

Check `strata launch --status` for an existing instance. Preview the model, hardware fit, downloads and free space.

```sh
strata launch --family qwen4-35b-a3b --model UD-IQ4_XS --context 32k --kv int8 --parallel 1 --vision off --access local --port 8080 --drafting auto --plan
```

If the plan fits, the following command accepts installation, may download tens of GB, writes the Strata launch configuration and starts the server.

```sh
strata launch --family qwen4-35b-a3b --model UD-IQ4_XS --context 32k --kv int8 --parallel 1 --vision off --access local --port 8080 --drafting auto --yes --no-tui
```

Confirm the address with `strata launch --status`. The usual client base URL is `http://127.0.0.1:8080/v1`. Run `strata launch --stop` only for your own idle instance.

## Choose a workload

With Python 3.10+ in this checkout, each line below **prints** a command for inspection. Copy the printed plan into your shell before using the start command.

```sh
python guide.py basic
python guide.py daily
python guide.py agent
python guide.py daily --vision cpu --port 8090
python guide.py daily --start-command
```

- **basic** uses 32K and leaves cache sizing to Strata.
- **daily** uses 64K, two prompt checkpoints and a 768 MiB conversation budget.
- **agent** uses 128K, a 1,536 MiB budget and an 8 MiB host exchange block. Try this only with sufficient free memory.
- **lab** contains separate source experiments. The 99.06% synthetic input reuse result required custom controller behavior. No published preset promises that result.

All three plans and their argument translation were checked with [423943b6](https://github.com/Niko1221/Strata/tree/423943b60bfdeb528a0eed41f30a4675ba96dafd). GPU measurements used custom builds on one RTX 5060 Laptop. There is no controlled throughput comparison between these three presets. The optional storage experiments can retain sensitive data. Never publish a launch profile, chat, checkpoint, token stream or raw log.

Run `python -B -m unittest discover -s tests -v` to check the local guide. See [attribution](THIRD_PARTY.md) and [license](LICENSE).
