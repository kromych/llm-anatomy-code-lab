# Run a Try it experiment

The headings below follow the boxes in the book. To check a result on a
machine with no models, start with [the recorded arithmetic answers](#14-change-the-score-without-rerunning-a-model).

Start at the root of this supplement. Directory links below give the
working directory for that experiment. Use a fresh working copy for
experiments that write files. Leave the shipped records intact. Before
installing software, take the inventory in Appendix A and choose a private
scratch directory outside the checkout. Keep logs and model downloads out
of version control.

Unless a box names another package, Python 3.11 or later with its standard
library suffices for the Python programs. For packages, use a fresh virtual
environment. The framework and evaluation experiments used Python 3.14.
Commands use a POSIX shell. In PowerShell use `python` for `python3`,
`curl.exe` for curl, and one line per command. Run shell scripts in their
specified environment. The systems in Appendix A are those tested in the
lab. A working directory or shell translation here is a way to try the
experiment elsewhere, without a claim that we ran it there.

When a server is needed, run it in a separate terminal with its listener
on `127.0.0.1`. Wait for it to start before running the client. Stop
the server with Ctrl+C when done, especially before reusing its port for
another model. The first `-hf` run needs network access and disk space
for the model. Ports below apply to the box, even when the archived
measurement used a different free port.

## 1. A first exchange

From the supplement root start
`llama-server -hf ggml-org/gemma-3-1b-it-GGUF --host 127.0.0.1 --port 8080`.
In the second terminal run `python3 code/ch01/hello_seam.py`.
[The client](code/ch01/hello_seam.py) prints the first message's content.
Check that you received text before judging the explanation. Chapter 11
uses a different model for tools.

## 2. Look inside a model without downloading it

In [code/ch02/scripts](code/ch02/scripts) keep `stread.py` beside
`stlib.py`. A server that honors HTTP byte ranges is needed.
No inference engine is involved.

```sh
python3 stread.py hf:HuggingFaceTB/SmolLM2-135M/model.safetensors model.norm.weight 4
```

Check that the first weight is 1.75. Omit the last two arguments
to list tensors.

## 2. The first megabytes of a GGUF file

In [code/ch02/scripts](code/ch02/scripts) use the same range reader.

```sh
python3 ggufread.py hf:ggml-org/gemma-3-1b-it-GGUF/gemma-3-1b-it-Q4_K_M.gguf
```

A local little-endian GGUF v3 path also works. Use a file you can read.
The Ollama comparison requires its separate Gemma blob. The remote reader
needs the tensor table to fit in the first 16 MiB.

## 3. Encode with GPT-2's own tables

In [code/ch03/scripts](code/ch03/scripts) fetch the tokenizer with curl.
No model weights are needed.

```sh
mkdir gpt2
curl -fL -o gpt2/tokenizer.json https://huggingface.co/openai-community/gpt2/resolve/main/tokenizer.json
python3 bpe.py gpt2/tokenizer.json "Hello world"
```

Look for `[15496, 995]`.

## 3. Render a real template

In [code/ch03/scripts](code/ch03/scripts) install Jinja in the active
environment and render the configuration.

```sh
python3 -m pip install jinja2
mkdir qwen3
curl -fL -o qwen3/tokenizer_config.json https://huggingface.co/Qwen/Qwen3-8B/resolve/main/tokenizer_config.json
python3 render.py qwen3/tokenizer_config.json
```

For the HTTP half, start
`llama-server -hf ggml-org/Qwen3-1.7B-GGUF --port 8080` and use the
box's curl requests to `/apply-template`, `/tokenize` and `/detokenize`.
Check that the last request recovers “Hello world”.

## 4. The ggml blocks in a page of Python

In [code/ch04](code/ch04) create an empty destination. The downloader
uses Hugging Face byte ranges for SmolLM2-135M-Instruct weights and
Bartowski's F16, Q8_0 and Q4_0 files. The checks import `quant.py`.

```sh
mkdir blocks
python3 fetch.py blocks
python3 verify.py blocks
python3 verify2.py blocks
```

For the separate Q4_K comparison install `gguf==0.19.0` and use
`python3 q4k.py Qwen3-1.7B-Q4_K_M.gguf blk.0.attn_k.weight` with
a local file from `ggml-org/Qwen3-1.7B-GGUF`. Compare
[the saved checks](code/ch04/results).

## 4. Quantize a model and measure the damage

Use an empty scratch directory. Place the F16 file from
`bartowski/SmolLM2-135M-Instruct-GGUF` there as `model-f16.gguf`.
Run llama.cpp's `scripts/get-wikitext-2.sh` there and confirm you have
`wikitext-2-raw/wiki.test.raw`. Make `calibration.txt` from training
text, keeping the test text separate. The lab used the first 200 KB.
The box runs `llama-quantize`, `llama-imatrix` and `llama-perplexity`
locally. Allow 14.8 GB for `base.kld` alone, plus space for all model
copies and inputs. Reuse that baseline for both quantized files.
[Archived output](code/ch04/results) lets you compare the scores offline.

## 5. Run the forward pass

In [code/ch05/scripts](code/ch05/scripts) install NumPy and put
`config.json`, `model.safetensors` and `tokenizer.json` from
`HuggingFaceTB/SmolLM2-135M` in a fresh `smollm2/` as in the box.
Use the base checkpoint. No server is needed.

```sh
python3 -m pip install numpy
python3 ../../ch03/scripts/bpe.py smollm2/tokenizer.json "The capital of France is"
python3 forward.py smollm2 504 3575 282 4649 314
python3 dist.py smollm2 logits.npy 504 3575 282 4649 314
python3 sample.py logits.npy 7042
```

The last command reads the logits just produced. Compare small
machine-dependent differences with [the records](code/ch05/results).

## 6. The engine's own count

In [code/ch06/code](code/ch06/code) put `llama-server` on the search
path and leave port 8080 free. The script starts and stops the engine
itself. Compare the reported buffer sizes.

```sh
python3 kvbuf.py ggml-org/Qwen3-1.7B-GGUF --port 8080
python3 kvbuf.py ggml-org/Qwen3-1.7B-GGUF --port 8080 -ctk q8_0 -ctv q8_0
python3 kvbuf.py ggml-org/gemma-3-1b-it-GGUF --port 8080
python3 kvbuf.py ggml-org/gemma-3-1b-it-GGUF --port 8080 --swa-full
```

## 6. Watching the prefix cache of llama-server

In [code/ch06/code](code/ch06/code) start
`llama-server -hf ggml-org/gemma-3-1b-it-GGUF --port 8080`.
Run `python3 cachetest.py`. Look at computed tokens on the second
request. Leave enough context for over 8,600 prompt tokens plus the
reply. For the checkpoint experiment restart with `-np 1 -lv 4` and run
`python3 swatest.py http://127.0.0.1:8080/v1`. The
[clock experiment](code/ch06/results/cachetest-time.txt) is saved too.

## 7. A draft model in llama-server

In [code/ch07/work](code/ch07/work) use a build with draft-model support
and memory for both models. Run the client in the second terminal.

```sh
llama-server -hf ggml-org/Qwen3-8B-GGUF -np 1 -c 8192 --port 8080 \
  -hfd ggml-org/Qwen3-1.7B-GGUF:Q4_K_M --spec-type draft-simple --spec-draft-n-max 4
python3 spectest.py http://127.0.0.1:8080/v1
```

Compare accepted drafts for the edit and the prose task.

## 7. Measure a server

In [code/ch07/work](code/ch07/work) start
`llama-server -hf ggml-org/gemma-3-1b-it-GGUF -np 4 --port 8080`.
For a model-free run use `python3 mock.py 8080 0.05 0.01 40 4` as
the server. From the second terminal compare the wait for the first chunk.

```sh
python3 loadgen.py http://127.0.0.1:8080/v1 32 4
python3 loadgen.py http://127.0.0.1:8080/v1 32 8
```

## 8. Which devices does my build see?

From any directory with a local GGUF, run `llama-cli --list-devices`
and compare `llama-bench -m model.gguf -ngl 0` with
`llama-bench -m model.gguf`, substituting your filename. The list
depends on the compiled backends and installed drivers. No server is needed.

## 8. The roofs of your machine

Stay in the directory with your local model. Use a model of a few
billion parameters and `llama-bench -m model.gguf` with each of the
options `-ngl 0`, `-ngl 0,8,16,24,99` and `-fa 0,1` in turn.
Partial offload needs a usable GPU. Compare supported kernels and
estimate rates from your hardware's bandwidth and peak arithmetic rate.
[Lab measurements](lab/bench) are available if a backend is absent.

## 10. Search by meaning

In [code/ch10/scripts](code/ch10/scripts) serve an embedding model on
port 8081. The client reads one passage per line.

```sh
llama-server -hf Qwen/Qwen3-Embedding-0.6B-GGUF:Q8_0 --embeddings --port 8081
python3 embed.py http://127.0.0.1:8081/v1 passages.txt "What guarantees that a model's answer is valid JSON?"
```

## 10. Test your own server

In [code/ch10/scripts](code/ch10/scripts) use
`llama-server -hf ggml-org/Qwen3-1.7B-GGUF --port 8080` and then
`python3 conform.py http://127.0.0.1:8080/v1 qwen3`.
Keep [Chapter 9's stream parser](code/ch09/scripts/stream.py) in place.
To compare Ollama, start the service if needed, run `ollama pull qwen3:1.7b`
and then `python3 conform.py http://127.0.0.1:11434/v1 qwen3:1.7b`.
Compare the returned fields across engines.

## 11. The loop on a real model

In [code/ch11](code/ch11) keep `tools.py` and `ws/` beside `agent.py`.
Start `llama-server -hf ggml-org/Qwen3-1.7B-GGUF:Q4_K_M --port 8080`.
Run `python3 agent.py "Which file defines the function quantize? Give its path."`
and check the answer against [ws/src/quant.py](code/ch11/ws/src/quant.py).

## 12. Watch a framework on the wire

In [code/ch12](code/ch12) use a fresh Python 3.14 environment and
`python3 -m pip install -r requirements.txt`. Work with the supplied
synthetic workspace and dummy keys. Start the engine and the proxy in
separate terminals. Use a new private directory for the log.

```sh
llama-server -hf ggml-org/Qwen3-8B-GGUF:Q8_0 --port 8082 --temp 0 --seed 1 --reasoning off -n 1024
d=$(mktemp -d) || exit 1
echo "$d"
python3 proxy.py 8182 http://127.0.0.1:8082 "$d/requests.jsonl"
```

In a third terminal run
`python3 output_typed.py http://127.0.0.1:8182` to ask the Oslo question
through PydanticAI and the Agents SDK. Compare request counts for the
two tags in `requests.jsonl` in the printed directory. The tags end in
`-dump`, so the log contains complete requests. [The saved replay](code/ch12/run2-8b/replay.txt)
is available without running the server.

## 13. Inspect a server

In [code/ch13](code/ch13) use Python and Node.js with `npx`. The first
invocation downloads the pinned Inspector package. In CLI mode the
Inspector starts the server over stdio and needs no model or HTTP port.

```sh
npx -y @modelcontextprotocol/inspector@2.15.0 --cli python3 files_server.py sample --method tools/list
npx -y @modelcontextprotocol/inspector@2.15.0 --cli python3 files_server.py sample --method tools/call --tool-name read_file --tool-arg path=todo.txt
```

## 13. One POST on the wire

In [code/ch13](code/ch13) start `python3 http_server.py sample 8765`.
From a second terminal send [call.json](code/ch13/call.json) with the
headers printed in the box. No model is needed.

```sh
curl -i -d "@call.json" -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -H "MCP-Protocol-Version: 2026-07-28" -H "Mcp-Method: tools/call" \
  -H "Mcp-Name: read_file" http://127.0.0.1:8765/mcp
```

Expect a response containing the lines of [todo.txt](code/ch13/sample/todo.txt).

## 13. A tool call from end to end

In [code/ch13](code/ch13) start
`llama-server -hf ggml-org/Qwen3-1.7B-GGUF --port 8080`. Run the
following client, which starts the file server as a child process.

```sh
python3 mcp_agent.py http://127.0.0.1:8080/v1 \
  "Which file lists the tasks, and what is the first task?" python3 files_server.py sample
```

Check the first task against `sample/todo.txt`.

## 14. Change the score without rerunning a model

In [code/ch14](code/ch14) run `python3 -B summarize.py` offline.
It regrades stored transcripts and needs no engine, packages, or network.
Look for 12 + 9 correct in the first row and compare with the old flags.
[The server README](code/ch14/numbers/README.md) describes the optional
fresh runs using llama-server on 8083 and Ollama on 11434.

## 15. Watch a harness assemble its context

Use a disposable account with no private projects, credentials, or
connected tools. The proxy records complete request bodies. Keep its
output private. In [code/ch15](code/ch15) use a shell on macOS, Linux
or WSL. Start a local engine, for example
`llama-server -hf ggml-org/Qwen3-8B-GGUF:Q8_0 --port 8084 -c 40960 -np 1`.
In a second terminal prepare a disposable copy and a separate log directory.

```sh
d=$(mktemp -d) || exit 1
cp -R task "$d/task"
echo "$d"
python3 proxy.py 8184 http://127.0.0.1:8084 "$d/log.jsonl" "$d/dumps"
```

Open the printed directory's `task` copy in a Chat Completions harness.
Set its base URL to `http://127.0.0.1:8184/trial/v1` with a dummy key.
Keep approval checks on. Ask which test covers an even number of values.
Inspect `dumps/trial-01.json` and stop the session and proxy. The benchmark
scripts use different approval settings and are separate experiments.

## 16. Run the probes

In [code/ch16](code/ch16) read [the saved macOS results](code/ch16/results/macos-m1ultra-2.txt)
first. The live experiments need a disposable machine. The scripts
create a temporary workspace and a local listener on an assigned port.
No model is involved.

* On macOS, use Python and `sandbox-exec` with `./run-unix.sh none seatbelt`.
* On Linux, use Python, Bubblewrap, a C compiler and a kernel supporting
  the requested restrictions for `./run-unix.sh none bwrap landlock seccomp`.
* On Windows, the AppContainer experiment changes access to the desktop
  window station **until logoff**. Save work, use a fresh disposable session
  with Windows PowerShell and .NET, and log off afterward. Run
  `powershell -File run-windows.ps1` for probes. Adding `-Times 20`
  tests startup time instead.

Compare the host's observations with the program's report of success.

## 17. A task on your own machine

In [code/ch17](code/ch17) install `inspect-ai`, `openai` and `datasets`
in a fresh environment. [The package list](code/ch17/requirements.txt)
records the versions. The first run downloads GSM8K. Use a local Gemma 3
1B Q8_0 GGUF with `llama-server -m google_gemma-3-1b-it-Q8_0.gguf --port 8086 -c 32768 -np 8`.
Substitute your file path. In the client terminal run

```sh
export LOCAL_BASE_URL=http://127.0.0.1:8086/v1 LOCAL_API_KEY=none
inspect eval gsm.py --model openai-api/local/gemma --temperature 0 --max-tokens 768 --max-connections 8
```

For Ollama on port 11434, pull `gemma3:1b` and run
`inspect eval gsm.py --model ollama/gemma3:1b --temperature 0 --max-tokens 768`.
Use `inspect view` to inspect how the first hundred questions were scored.
