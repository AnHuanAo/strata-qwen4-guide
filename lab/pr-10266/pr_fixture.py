"""Generate four synthetic GEN lines or check a captured stderr. No service, model or user history is opened."""
import argparse
import json
from pathlib import Path
import sys


def emit(pack):
    from serve import frontend
    from serve.server import Service
    from strata_tokenizer import Tokenizer

    def read(name):
        return (pack / name).read_text(encoding="utf8")

    vocab = json.loads(read("vocab.json"))
    tokens = [None] * len(vocab)
    for token, index in vocab.items():
        tokens[index] = token
    spec = json.loads(read("tokenizer.json"))
    tok = Tokenizer(tokens, read("merges.txt").split("\n"), json.loads(read("token_type.json")),
                    spec["pre"], spec["special_ids"], normalizer=spec.get("normalizer"))
    frontend.use_family("qwen4")
    service = Service.__new__(Service)
    service.hy4 = service.ling32 = False
    service.family = "qwen4"
    service.template = frontend.ChatTemplate(pack / "chat_template.jinja")
    service.tok = tok
    service.literals = frontend.literal_tags(getattr(tok, "control_tokens", ()))
    service.prompts = None

    def msg(role, content):
        return {"role": role, "content": content}

    for revision in ("one", "two"):
        for profile, tag, pad in (("A", "ORBIT-271", " k"), ("B", "MINT-642", " z")):
            messages = [
                msg("system", "Return the project code only. " + profile),
                msg("user", "Project " + tag + pad * 4630 + " Record " + tag + "."),
                msg("assistant", tag),
                msg("user", "Reference " + revision + " t" * 1100 + " Return " + tag + " only."),
            ]
            body = dict(messages=messages, chat_template_kwargs={"enable_thinking": False})
            ids = service.encode_prompt(*frontend.openai_to_messages(body), store=False)
            if len(ids) != 5809:
                raise ValueError("Tokenizer or template mismatch, expected 5809 tokens")
            print("GEN 16 " + ",".join(map(str, ids)), flush=True)
    print("QUIT")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("checkout", type=Path, help="PR checkout root or packaged control directory")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--tokenizer", type=Path)
    group.add_argument("--stderr", type=Path, help="Dedicated synthetic engine log only")
    args = parser.parse_args()
    terminal = args.checkout.resolve() / "terminal"
    if not terminal.is_dir():
        terminal = args.checkout.resolve()
    sys.path[:0] = [str(terminal), str(terminal / "tools")]
    if args.tokenizer:
        emit(args.tokenizer)
    else:
        from serve.server import ConvCacheLog
        stats = ConvCacheLog().poll(str(args.stderr), 0)
        print(json.dumps({key: stats.get(key) for key in ("parks", "restores", "refused_total", "refused")}))
