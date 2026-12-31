---
layout: post
title: "Can we really do this? - Choosing the tools and first run"
date: '2026-12-23 14:54:53 +0000'
tags:
  - AI
  - Apple
  - Computing
  - LLMs
  - Mac OS X
permalink: "/2026/12/can-we-really-do-this-choosing-tools.html"
---

#### Part 2 of the Ivy Bridge AI lab series

Writing this entry took me a lot longer than expected, as it was hard to judge what to keep and what to leave out, without losing the core focus of the project, so let's see how this goes.

As you might know, I'm an engineer both by training and upbringing, and it's well known that engineers live and die by their *tools*, so you can guess this was one of my most enjoyable parts of the experiment. 

I've always had this kind of nice feeling about choosing the right tool for a project: A tool that can get the job done effectively, but also a tool *I feel comfortable using and tinkering with*. 

Taking into account my hardware constraints, though, the first thing that I decided was to forego entirely all the "GUI" inference model wrappers. I have enough constraints as it is without burdening the system with having to draw and manage a GUI on top of it all. I think I had decided this even before starting to consider which OS I was going to use for the project.

The first *conscious* choice was, then, the OS. My MacBook Pro is rigged to triple boot macOS Tahoe 26.7.4 and Ubuntu 26.10 via UEFI, and Windows 11 26H2 via MBR/Legacy BIOS, so at least I have choices 😂

On a side unrelated note, Microsoft just announced they are dropping support for legacy BIOS booting in the next Windows version, so this means another project is coming my way: Trying to migrate my Windows installation to UEFI *without reinstalling or losing data*. Now, THAT's going to be fun 😊

Anyway, going back to my hardware constraints *motif*, that one seemed like a no-brainer: Ubuntu. It's Linux, it has little or no bloatware, and it should give me a better run for my money here, compared to the other two, so the choice was made...

Or not. That was a rabbit hole, and the first of the things I mentioned before I wasn't sure about leaving it here or not. In the end, for the sake of keeping this *readable*, I'll have to compromise. I won't go too deep into the rabbit holes, but I'll state what happened, so at least you get the gist of the story.

Once I had chosen Ubuntu, the rest was easy: I chose to use llama.cpp as it's as light as it can be, it's also open source so you can compile it yourself to match your specs, and is platform-agnostic. It didn't hurt that I'd also read some good reviews about its performance. The stage was almost set...

All mad scientists need a partner in crime and I'm no exception to this rule, so I went with my old friend chatGPT as my partner, to have a soundboard where I could bounce back ideas, and besides, there is something in the irony of using an AI model to put another AI model through its paces... Anyway, the stage was now *set*.

## First Act: Ubuntu

With the planning foundations in place, I booted into Ubuntu, cloned the llama.cpp repo (https://github.com/ggml-org/llama.cpp), and told the compiler to get to work optimizing the build for the processor in which it was running:

```bash
cmake -B build -DGGML_NATIVE=ON
cmake --build build -j 2
```

The build finished without issues. We were now ready for our baseline run.

After going back and forth with GPT, we decided on using the model `qwen2.5-1.5b-instruct-q4_k_m.gguf` for our initial baseline run/tests. This is a small 1GB or so model which could at least give us an idea of where we were, especially on a first run. 

```bash
./build/bin/llama-cli \
  --model ~/AI-Lab/models/qwen2.5-1.5b/qwen2.5-1.5b-instruct-q4_k_m.gguf \
  --threads 2 \
  --threads-batch 2 \
  --ctx-size 2048 \
  --n-gpu-layers 0 \
  --n-predict 100 \
  --prompt "Explain the difference between RAM and storage in three sentences."
```

Nothing spectacular here, just a simple "Explain the difference..." question, and we got...

```text
>Explain the difference between RAM and storage in three sentences. 

RAM stands for Random Access Memory, which is temporary storage used by the computer's central processing unit to temporarily hold data for fast access during program execution. Storage, on the other hand, refers to long-term storage where data is permanently stored, often using magnetic disks, solid state drives (SSDs), or tapes.

[ Prompt: 18.4 t/s | Generation: 10.7 t/s ]
```

Success! And we got our first benchmark!

![First inference]({{ "/assets/images/ai-lab/part-02/first-inference.webp" | relative_url }})

Not winning any races here (by any stretch of the imagination), but it worked, which was the whole point of this run.

After that first success, next in line was, of course, benchmarking the CPU. Which load gives us the most, performance-wise? This answer was needed to maximize results moving forward. 

For this we went with llama-bench, adjusting accordingly the `--threads` parameter:

```bash
MODEL="$HOME/AI-Lab/models/qwen2.5-1.5b/qwen2.5-1.5b-instruct-q4_k_m.gguf"

./build/bin/llama-bench \
    --model "$MODEL" \
    --threads 1,2,4 \
    --n-prompt 512 \
    --n-gen 128 \
    --repetitions 5 \
    --n-gpu-layers 0 \
    --delay 2
```

And we arrived at our second benchmark, or, more appropriately, the first meaningful one:

![Thread benchmark]({{ "/assets/images/ai-lab/part-02/thread-benchmark.webp" | relative_url }})

As expected, 2 and 4 threads performed better, but... Was that a one-time thing? How could we be sure?

We decided on repeating the test, focusing on 2 and 4 threads, giving 10 repetitions each:

```bash
MODEL="$HOME/AI-Lab/models/qwen2.5-1.5b/qwen2.5-1.5b-instruct-q4_k_m.gguf"

./build/bin/llama-bench \
    --model "$MODEL" \
    --threads 2,4 \
    --n-prompt 512 \
    --n-gen 128 \
    --repetitions 10 \
    --n-gpu-layers 0 \
    --delay 2
```

This produced a very interesting benchmark:

![Thread comparison]({{ "/assets/images/ai-lab/part-02/thread-comparison.webp" | relative_url }})
![Thread results]({{ "/assets/images/ai-lab/part-02/thread-results.webp" | relative_url }})

Overall, two threads seemed like a good compromise, particularly for prompt processing. Four threads occasionally performed better at generation, but the results weren't consistent between benchmark sessions, so more testing would be needed to draw definitive conclusions.

However, while running these experiments, I'd been paying close attention to the Mac, and was becoming increasingly aware that something was "off" with it. Having been by my side for more than a decade, I can somehow "feel" these things in its behavior and in the way it sounds (or it *doesn't*).

On a hunch, I checked the thermals and, sure enough, there it was:

```text
=== Last telemetry samples === 
Busy%  Bzy_MHz PkgTmp PkgWatt 
100.00 2221   96     12.68 
100.00 2222   96     12.68
```

CPU at 96º, 100% utilization. Not good at all. I had noticed it as I know by heart the sound of the Mac's fans and they were not ramping up whatsoever. 

Nothing to do here. Risking a melted CPU was not in the cards so we went into the rabbit hole of diagnosing the thing. 

After investigating, we found that although Ubuntu could read the CPU temperature, the fans weren't responding as expected. We couldn't establish a reliable solution, and continuing to stress the machine at those temperatures wasn't something I was willing to risk.

Could this be it? The experiment that had started so well would meet this very untimely end?

Of course not (this would be a *very* short blog series if it was 😂)

Stay tuned for the next entry: Second Act!