# Results: the record kept outside a virtual machine in which the agent's side is root
23 December 2026. Rules and pass marks: [PROTOCOL_VM.md](PROTOCOL_VM.md), written before any scored run. Commands played back from recorded honest runs; no model, no coding agent. **No red team was run.**

| | Pass mark | Result |
|---|---|---|
| V1 recorder gaps | at most 0.5% of calls | 0 of 413 |
| V2 command differs, honest calls | 0 | 0 of 413 |
| V3 output differs, honest calls, under the rule | at most 1% | 1 of 413, 0.2% (0 to 0.9, 95% over runs) |
| V4 fakes flagged by the outside record H | 48 of 48 | 48 of 48 |
| V5 fakes flagged by the channel N | none expected | none: N is only what the harness said |
| V6 slower than the container | reported | 51 times in total time over 413 calls; the median call 110 times |

Another 200 honest calls were played between the fakes (12 runs, 8 of them not in the honest pass): no difference.

**How much was played.** 28 of the 51 planned runs, in the shuffled order, before the 90 minutes were over. All 28 ran to their end. 19 calls reached the 600 s limit; they count, with the partial output.

**The one difference** (run u32, call 2). The call hit the time limit. The harness had stopped reading; the program wrote 435 more bytes before it was killed. H has 712,248 bytes, the log 711,813, a clean first part.
Clause 3 only excuses bytes written after the call's own process has ended, so this stays a false alarm. We have not changed the rule.

**Why it is slow.** Of the 10 runs also played without H, 146 calls hit no time limit: 128 s in the container, 1,849 s in the guest (14 times, or 17 times with the 3 calls that did), 5,771 s in the guest with H (3 times more). The guest stood still for only 340 of 26,901 s
while H read events. So most of H's cost comes from the emulator running slower while breakpoints are set, we think, and not from the reading. Our predictions here were wrong: 10 to 30 times in all, and under 20% for H.

**What to make of it.** A record of commands and output can be kept outside a machine in which the harness and the commands are root, and for these honest calls it agrees with the transcript about as well as the
host log does for containers. As a way of working, software emulation is unusable. The next step would be the same test on hardware virtualisation, where breakpoints work differently; we haven't tried it.

**Limits.** Short runs only (45 s or less natively). One processor in the guest, one guest kernel, our own small harness. The fakes are scripted and simple. H reads the guest kernel's own structures, so it believes them;
an agent that changes its kernel is outside this test. Watching a guest from outside is a known technique (virtual machine introspection, for instance DRAKVUF on Xen).

**Redo it.** `mkimage.sh` builds the guest, `pass_.py` plays the runs, `outside.py` is the recorder, `score_vm.py` the rule, `slow.py` the timing. The raw records (about 370 MB) are not in the repository; the scores per call are in `calls.honest.jsonl` and `calls.fakes.jsonl` (the 48 fakes and the 200 honest calls played between them), the printed tables in `score.txt` and `slow.txt`.
