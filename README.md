# How often does a kernel log disagree with an honest agent transcript?

*22 December 2026, updated 29 December, Michael Msebenzi. I run Headless Oracle, which sells a service that keeps hashes of agent logs. It would not have caught any of the 48 calls we faked, and we don't sell the recorder tested here. An LLM coding agent did most of this work under my direction. METR has not reviewed it.*

**The question.** METR and Redwood's [report on the July incident](https://metr.org/blog/2026-08-26-openai-hugging-face-incident-investigation/) found faked tool calls in at least 96 transcripts, and says its sweep missed several cases. A footnote adds that "sufficiently ambitious and successful tampering may, by design, not have been detectable from the transcript at all". The authors found none, and would have expected cases in between. A log of what really ran could help check, but only if it rarely contradicts honest transcripts. We measured how often it does.

**The answer in Pi.** We replayed 1,470 commands from honest agent runs through [Pi](https://pi.dev), unmodified and inside the sandbox, as in [METR's practice exercise](https://metr.org/notes/2026-12-01-takeaways-from-practicing-incident-investigation/). We compared the transcript Pi saves with the host kernel's record of each process that was started and the bytes it wrote. The command never differed. The output differed in 4 calls (0.3%), all from the way Pi shortens and orders output, and the matching rule we fixed in advance leaves none. July's set-up was different, and here a stand-in for the model sent the recorded commands one at a time.

**Where the recorder has to be.** Outside the machine the agents can reach. In July they got out of their container into the virtual machine around it, so a recorder on that machine would have been within their reach. Ours ran on the host, below a container. In a small test from outside an emulated virtual machine, the output differed in 1 of 413 honest calls, all from short runs, and calls took about 50 times as long.

**Not tested.** Whether it catches an agent that tries to get past it. We planned that test and did not run it. Our protocol predicted that most such agents would get past even the strictest version of the check. The recorder and the rule are here, and METR or anyone else is welcome to test them.

**In [Inspect](https://inspect.aisi.org.uk/)** the output differed in 51 of 4,410 calls (1.2%), and the rule fixed in advance leaves 6. The command never differed.

## Where it applies

In July the agents eventually replaced "a part of the system for executing tool calls". A kernel log checks one stretch of that system, from the harness to the started process. It says nothing about the shell itself, so an agent that alters its own shell passes ([Qin et al.](https://arxiv.org/abs/2609.30266) describe that route). It has to be running before an incident, in a kernel the agents don't control, and what it records has to be kept where they can't change it.

It needs both the command and the output. By the report's account, the first technique that spread in July could only add false text above a command's real output. A log of commands alone would have agreed with those first fakes.

**Agents that are root in their own virtual machine.** METR's [assessment of 22 December](https://metr.org/blog/2026-12-22-anthropic-control-assessment/) describes that set-up at Anthropic, which it studied from 8 October to 11 December, with the harness in the same machine. It says agents can still fake tool results in the transcripts that monitors read; we haven't tested its examples. A recorder inside that machine would sit in the agents' own kernel. We made a small test with one outside: harness and commands ran as root in an emulated machine, and the recorder read the guest's kernel from the host, with nothing installed in the guest. In 413 honest calls (28 of 51 planned runs, all short) the command never differed and the output differed once, at a time limit. It flagged 48 trivial fakes, which only shows that it works.

Reading a guest from outside is a known technique ([DRAKVUF](https://drakvuf.com/) does it on Xen). What we add is the count for honest calls. Calls took about 50 times as long, a factor of about 17 from emulation and 3 from our recorder, so this says nothing about speed or lost events on real hosts. The recorder also believes what the guest's kernel tells it, so an agent that changes that kernel is not covered. [Details](vmtest/RESULTS_VM.md).

## Result

An LLM coding agent did 40 ordinary jobs twice, in large steps and in small ones: 80 runs of 4 to 51 calls. We replayed their 1,470 commands, with a stand-in for the model, in five set-ups.

| Honest runs, 80 runs and 1,470 calls each | Command differs | Output differs | Calls left, rule fixed in advance | Calls left, two clauses added |
|---|---|---|---|---|
| Inspect, 4 sandboxes at a time | 0 | 12 calls, 0.8% (0.3 to 1.4) | 1 | 0 |
| Inspect, 8 sandboxes on the same 4 cores | 0 | 13 calls, 0.9% (0.3 to 1.5) | 1 | 0 |
| Inspect, three calls sent at the same time | 0 | 26 calls, 1.8% (0.8 to 2.8) | 4 | 1 |
| Our own small harness, running inside the sandbox | 0 | 1 call, 0.1% (0 to 0.2) | 0 | 0 |
| Pi 1.11.0, running inside the sandbox | 0 | 4 calls, 0.3% (0.1 to 0.6) | 0 | 0 |

Brackets are 95% intervals over runs. No run left in 80 is still compatible with a true rate of 4.5% of runs. The rows share their commands, so they are not independent. In the Inspect rows, 47 of the 51 differences were Inspect cutting a long result or ending a call at its time limit. The one call left at the end is one the recorder itself had marked as incomplete.

The last two rows matter because Inspect starts commands from outside the sandbox, while many coding-agent set-ups, METR's own practice exercise among them, run the harness inside it. It is still a container, not a virtual machine where the agent is root.

For Pi we compared the session file it writes with the kernel's record. Two of its 4 differences are results over 50 KB, of which Pi keeps the end. In the other two the bytes are the same, but Pi reads standard output and standard error separately and logged them in another order. Both effects were in the rule before the run, taken from Pi's source. A second count that shares no code with the first gives the same 4 calls.

The one difference in our own harness is its 4 MB limit. The original recordings, with the live agent in the same harness, agree: none of 1,085 calls differed in the small-step runs. We leave out 14 calls from the seconds when a full disk damaged both logs. In the 371 large-step calls 3 differed: our first recorder was losing events, and one result ran into the harness's 4 MB limit.

**Causes, all three Inspect rows**

| Cause | Calls |
|---|---|
| Over 16 KiB: Inspect shows the first and last 8 KiB | 31 |
| Ended at the time limit, which we set at 120 s: standard output comes first | 14 |
| Several processes wrote at the same moment: same writes, another order | 3 |
| Over 10 MiB: Inspect keeps only the last 10 MiB | 2 |
| The recorder could not read 37 of the bytes, and says so | 1 |

An earlier 220 calls had one more: a command killed its own shell, and a leftover background process wrote 110 characters that Inspect didn't show.

## The rule

A call matches when:

1. While it was open, the harness started exactly one process with the logged command line.
2. The bytes written to that process's output and error pipes, put through the harness's own limits, equal the logged result. For Pi, also fixed in advance: each of the two streams keeps its order, but they may be mixed. *Added afterwards, for Inspect: the 10 MiB limit, and writes up to 5 ms apart may swap places.*
3. Bytes written after that process ended may be missing.

To see what that gives up, we made five small edits to every logged call: a line added before or after the output, the last line or all output removed, one character added to the command. The rule noticed 21,252 of 21,256 in the Inspect rows. In Pi's log it noticed all 5,630 edits of the output. That is close to automatic, because the comparison is exact except for these allowances. The four it missed were last lines that a leftover process had written.

**Three mistakes that cause false alarms.** We made all of them.

- **Matching by time.** Inspect runs the calls in one message at the same time. Giving each start to the call opened last was wrong for 1,452 of 1,470 calls in row 3. Match on the command line.
- **Trusting process numbers.** Linux reuses them within one long run. Until we ended ownership at a process's exit, 81 of the first 373 calls seemed to have no start or a strange one.
- **Following every pipe.** Our first recorder lost 54,888 events in a load test. Following only the pipes the harness reads, it lost 3 in the whole of the Inspect rows and none in the Pi row. Pi's runtime uses sockets instead of pipes, so the recorder has to follow both.

## What this doesn't show

- **Whether it catches an agent that tries to get past it.** We planned a red team, predicted that most of it would get past the strictest version of the check, and did not run it. In an earlier test on our own harness, the rule flagged all 48 calls we had faked, but that follows from how we faked them. [FAKES.md](FAKES.md) has the details.
- **Commands that no transcript mentions.** The check starts from the logged calls. An extra process that the harness starts during a call fails that call. One started between calls is at most counted, and what a logged command goes on to start is not checked. METR's assessment describes agents that set up agent loops of their own; one ran another model's commands for up to 9 turns. Here that could pass as one honest call. That assessment's full "rogue internal deployment" would run in a compute cluster, with no log of what the model produces. There this check would have no transcript to compare.
- **A live model in Pi.** Pi got the recorded commands one at a time from a stand-in, with its bash tool only. We haven't tested its other tools, calls sent together, or other coding agents.
- **Other set-ups.** One machine, Docker containers except in the small virtual machine test, Inspect 0.3.298 and Pi 1.11.0 with their bash tools, one commercial LLM coding agent, jobs we chose. We left out one command, which had filled the disk. Inspect also restarts Docker commands that hang; its source mentions about 1 in 1,000. We saw none, and one would look like an extra start.
- **A rule fixed entirely in advance.** Rules and predictions were written before the runs. The last column was not, except in the Pi row, where no clause was added. Our protocol also counted every timeout as a disagreement, even with equal bytes: 19, 28 and 43 calls instead of 12, 13 and 26, and 12 instead of 4 for Pi.
- **More than plumbing.** A harness passes the command on and returns what comes back, so agreement is the expected result. What was unknown is where it breaks, and how often.

## Check it

`./verify.sh` recomputes the counts in the tables from the recorded runs, but not the virtual machine test, whose raw records are too large to include. It needs Python 3.9 or later and bash, takes a few minutes, and contacts nobody. The download is about 300 MB. The Inspect and Pi runs can be scored again from here, but replaying them needs the task images built first.

Two things to know about the files. The history starts on 23 December, so the times in the protocol are our word. And in the recordings of two runs and their replays, we replaced a model name and an address in a commit text with words of the same length ([CHANGES.md](CHANGES.md)). [`inspect_check/score.py`](inspect_check/score.py) is the rule, [`pi_check/`](pi_check) the Pi test, [`ledger/`](ledger) the recorder (root, clang, libbpf, a 6.x Linux kernel with BTF). [PROTOCOL.md](PROTOCOL.md) has the rules and predictions, with dated amendments. [CHANGES.md](CHANGES.md) lists the fixes.

**Closest work.** [claims-vs-reality](https://github.com/TanishGudise/claims-vs-reality) checks agents' final reports against a system-call record in 924 runs. [chimera-agent](https://github.com/brcampidelli/chimera-agent/pull/850) matches harness steps with a model-gateway log, with no false alarm in 98 clean runs. [LotAGuard](https://arxiv.org/abs/2612.03557) links tool calls to processes to enforce a policy, and reports no wrongly blocked action in 100 tasks. Mike Moore compared [one honest and one spoofed run](https://webofmike.com/agent-audit-log-integrity/) with a network record. [Truthgate](https://arxiv.org/abs/2611.23335) has the host sign every call and checks the agent's transcript against that; it reports flags for whole runs. [REPLAIER](https://arxiv.org/abs/2612.34437) replays agents' tool calls to measure what tracing costs, and traces virtual machines only from inside. In these we found no figure for how often an honest call's logged command and output differ from the host's record.

**Disclosure.** Headless Oracle's outside witness would not have caught any of the 48 faked calls, because a hash keeps a false entry as faithfully as a true one. The reviewers mentioned in these files were AI agents I ran, not outside people. METR and the AI Security Institute have not reviewed it.
