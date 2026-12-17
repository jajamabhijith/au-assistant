"""
Ask from the terminal - the whole pipeline without the HTTP layer (Day 3, steps 4-5).

    python -m api.ask "What is the annual fee of the Zenith+ credit card?"      # one question (not saved)
    python -m api.ask "aur senior citizen ke liye?" --history "FD rates kya hai"
    python -m api.ask --chat                     # a conversation: follow-ups use earlier turns; every turn is saved
    python -m api.ask --chat --session <id>      # continue an earlier conversation
"""

import argparse

from core.common.masking import mask_pii


def run(question: str, history: list[dict], settings, assistant=None):
    from core.assistant.pipeline import Assistant
    return (assistant or Assistant.create(settings)).ask(question, history)


def show(u, a, mid=None):
    print(f"[{a.status} / route: {a.route}]  language: {u.language}  |  search: {a.search_query}"
          + (f"  |  message {mid}" if mid else ""))
    print("\n" + a.text)
    if a.sources:
        print("\nSources:")
        for s in a.sources:
            print(f"  [{s['n']}] {s['title']} ({s['date_kind']} {s['date']})\n      {s['url']}")
    if a.actions:
        print("\nActions: " + "  |  ".join(f"{x['label']} -> {x['url']}" for x in a.actions))
    if a.follow_ups:
        print("\nYou could also ask:\n  - " + "\n  - ".join(a.follow_ups))
    print(f"\nmodel: {a.model or '-'}  tokens: {a.tokens_in} in / {a.tokens_out} out  time (ms): {a.timings_ms}")
    if a.notes:
        print("notes: " + "; ".join(a.notes))


def chat(settings, session: str | None):
    from core.assistant.conversation import ConversationStore
    from core.assistant.pipeline import Assistant
    from core.db import apply_schema, connect
    with connect(settings) as conn:
        apply_schema(conn)                      # adds the new message columns on first use
    store, assistant = ConversationStore(settings), Assistant.create(settings)
    if session and not store.exists(session):
        raise SystemExit(f"No conversation {session}")
    cid = session or store.start("cli")
    print(f"Conversation {cid}  (empty line or 'exit' to stop)")
    while True:
        try:
            q = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not q or q.lower() in ("exit", "quit"):
            break
        u, a = run(q, store.history(cid), settings, assistant)
        mid = store.save_turn(cid, u, a, a.timings_ms.get("all", 0))
        print()
        show(u, a, mid)
    print(f"\nSaved as conversation {cid}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("question", nargs="?")
    ap.add_argument("--chat", action="store_true", help="interactive conversation, saved in the database")
    ap.add_argument("--session", help="continue this conversation id (with --chat)")
    ap.add_argument("--history", action="append", default=[],
                    help="an earlier turn, oldest first; 'assistant: ...' for the bot's turns (default: user)")
    args = ap.parse_args(argv)
    from core.config import load_settings
    if args.chat:
        return chat(load_settings(), args.session)
    if not args.question:
        ap.error("give a question, or use --chat")
    history = []
    for h in args.history:
        role, _, text = h.partition(":") if h.lower().startswith(("user:", "assistant:")) else ("user", "", h)
        history.append({"role": role.strip().lower(), "content": mask_pii(text.strip())[0]})
    u, a = run(args.question, history, load_settings())
    show(u, a)


if __name__ == "__main__":
    main()