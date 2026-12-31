---
layout: post
title: 'Old silicon, new tricks: Running local AI on a Mid-2012 MacBook Pro'
date: '2026-11-25 12:18:23 +0000'
tags:
- Computing
- AI
- LLMs
permalink: "/2026/11/old-silicon-new-tricks-running-local-ai.html"
---

## Part 1 of the Ivy Bridge AI lab series

Being a tech enthusiast is sometimes difficult, as you might not always be able to financially keep up with the constant evolution of computer hardware, so you have to choose your battles wisely.

Most of the times, one of these battles is simply not chosen, either because a piece of tech "still works fine", or because you have grown very attached to it, but... Sometimes I tend to exaggerate.

Currently my main Mac is a Mid-2012 MacBook Pro (yes, you read that one right). It has been faithfully by my side for almost 15 years now and so far it has never let me down. Being one of the last Macs that were user-expandable, of course I've made some modifications on it over the years, so its current specs are:

|           | Specification                                                                                     |
| --------- | ------------------------------------------------------------------------------------------------- |
| Model:    | MacBook Pro 9,2 (13-inch, Mid-2012)                                                               |
| CPU:      | 2.5 GHz Dual-Core Intel Core i5 ("Ivy Bridge")                                                    |
| Graphics: | Intel HD Graphics 4000 1536 MB (Shared)                                                           |
| RAM:      | 16 GB 1600 MHz DDR3                                                                               |
| Storage:  | Crucial CT2000MX500SSD1 2TB SSD                                                                   |
| OS:       | **Native Triple-Boot:**<br>macOS Tahoe 26.7.3 (via OCLP)<br>Windows 11 26H2<br>Ubuntu Linux 26.10 |

Even so, being a 2012 machine, it's a wonder that it can still be productive and that it can still keep up with all my computing needs, including *a ton* of emulators and VMs to run all my retro-computing *brouhaha*. It won't win any race by any stretch of the imagination, but it gets the job done, and that's what counts. 

As it is, its versatility has helped me stay current with almost all new technology, with one exception: AI. Anyway, as is my [wont](https://roundrects.arosania.dev/2025/01/when-theres-want-theres-will.html), I have been learning this topic as I usually do: Reading and grasping the core concepts as much as possible, with as much, or as little, experimentation I can manage on my work-issued machine. This can take you only so far, however, so I started poking around for a "solution".

My machine has no Apple Silicon and no Nvidia graphics card. Also, the processor is several generations old, ancient by today's standards, so it's impossible to run "decent" local models on it, right? RIGHT?

Well... What if it wasn't? I have done crazy things with this machine, so why can't I try one more, maybe a bit crazier than the rest? I mean, what's the worst that could possibly happen, save for a melted mess of silicon in an otherwise pristine mainboard?

And that simple idea led me to this: An experiment to find out whether modern LLMs can run _usefully_ on a machine that was designed long before they existed. 

Why? Because it's fun!

> "Mister Mallory, why do you want to climb Mount Everest?"
>
> "Because it's there!"

Well, also because *experimentation helps you learn*. And if you take nothing more from this post, let it be this: *No learning is ever wasted*.

So come with me into this series. We'll see how far a Mid-2012 MacBook Pro, llama.cpp, and patience, can take us, and how much we can learn about hardware and LLMs in the process.

And, to borrow a line from Captain Jean-Luc Picard (RIP, Sir Patrick Stewart. You'll be sorely missed)... 

"*Engage!*"
