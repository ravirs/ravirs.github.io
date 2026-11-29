---
title: Fifteen systems, six iPhone apps, and one home for all of it
date: 2026-12-01
summary: Why I rebuilt Kafka, Iceberg, Spark and Raft in miniature, what building six private iPhone apps taught me, and how I use AI pair programming without outsourcing the thinking.
draft: true
---

For the last few months I've been building in public-ish: apps on my phone, systems on my laptop, and a growing pile of repositories nobody could make sense of. This page is the fix. One place for everything, generated from a small manifest in each project.

## Why rebuild systems that already exist?

I use Kafka, Spark and lakehouse tables at work. I could explain them. I couldn't have *built* them. So I wrote a four-page requirements doc for each of fifteen systems and implemented the smallest version that meets it: an LSM tree, a Kafka, an Iceberg, a Spark, Raft, a CRDT editor, MVCC transactions, LLM-serving pieces, an MCP gateway, an agent runtime and a Go container runtime.

Each one has acceptance tests traced to its requirements, fault injection (crashes, torn writes, network partitions), and benchmarks written as hypotheses before I ran them. The first attempts often failed in useful ways. The vector index's simple neighbour pruning scored 0.0 recall on some queries because the graph had no bridges between clusters, until I added the HNSW diversity heuristic. The Raft benchmark stalled until I capped in-flight appends per follower, which is exactly why real implementations batch and pipeline.

## What building iPhone apps taught me

The six apps are small on purpose. Each one runs on the device with no account, backend, ads or tracking. That constraint turned out to be a design tool: when a speaking coach can't call a cloud model, you have to decide what you can measure honestly on the phone, and what to show when you can't measure it. (Clearspoke shows "Not available", never a fake zero.)

## How I use AI

I built most of this with Claude Code as a pair programmer, and I want to be upfront about it. Here's the split that works for me: I write the requirements and the acceptance tests' intent, review every change, run everything, and break it on purpose. The AI writes a lot of the code. The judgment calls stay mine.

## What's next

A weekly note on one lesson from one project, starting with what an LSM tree taught me about bloom filters, compaction and write amplification. If you work on data platforms or ship iOS apps, I'd like to compare notes.
