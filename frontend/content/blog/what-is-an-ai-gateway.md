---
title: "What Is an AI Gateway? A Developer's Guide to Controlling LLM Traffic"
date: 2026-12-01
description: "What an AI gateway does, how routing and security gateways differ, how to mask sensitive data in LLM prompts, and how to build a simple local gateway in Go."
tags: [AI, LLM, AI gateway, security, Go]
author: "Athreya"
feature_image: "./cover.webp"
slug: "what-is-an-ai-gateway"
---

## TL;DR

An AI gateway is a proxy that sits between your code (or your coding agent) and the model provider, so every LLM request and response goes through one place you control. Some gateways are built for routing: picking a model, retrying failed calls, caching and tracking spend. Others are built for security: checking what's inside prompts, responses, and tool calls, and deciding whether it should leave your machine at all. You can build a basic version of the second kind in under 60 lines of Go.

If you've built anything on top of an LLM API, you probably started by calling the provider directly. One base URL, one API key, done. Then a second model shows up. A teammate wires a coding agent into the same account, someone pastes a production log into a prompt to debug it, and the monthly bill arrives with no way to tell who spent what.

That's usually when the words "AI gateway" start coming up. This guide covers what a gateway does, the two quite different jobs people use one for, and how to run a small one on your machine that masks sensitive data before it reaches a model. If you followed our post on [streaming LLM responses in Go](https://hexmos.com/freedevtools/blog/streaming-llm-responses-in-go-terminal-chat-client/), you already have a client to point at it.

## What is an AI gateway?

An AI gateway (often called an LLM gateway) is a proxy that receives your application's model API calls, applies rules to them, forwards them to one or more model providers, and passes the responses back.

From your code's point of view, very little changes. If your client talks to an OpenAI-compatible API, moving to a gateway is usually a matter of swapping the base URL:

```bash
# before: straight to the provider
export LLM_BASE_URL=https://api.your-provider.com/v1

# after: through a gateway on your machine
export LLM_BASE_URL=http://127.0.0.1:8080/v1
```

What the gateway gets to see is the interesting part: the full request body (system prompt, messages, tool definitions, model name), the full response including streamed chunks, and every tool call the model asks for. Once all of that flows through one process, you can log it, change it, block it, or send it somewhere else.

## What does an LLM gateway do?

An LLM gateway does some mix of five jobs: routing, reliability, cost control, observability, and policy enforcement.

- **Routing:** sends each request to the right model or provider, for example, a small model for classification and a bigger one for code generation.
- **Reliability:** retries failed calls and falls back to another provider when one is down or rate-limiting you.
- **Cost control:** caches repeated prompts, tracks token spend per key or team, and enforces budgets.
- **Observability:** puts prompts, responses, latency, and token counts in one log instead of five.
- **Policy:** decides what's allowed to go out and come back, and changes requests that break the rules.

Few gateways do all five equally well, so it helps to split them into two groups.

## Routing gateway or security gateway: what's the difference?

A routing gateway decides where a request goes and how much it costs, while a security gateway decides what a request is allowed to contain and whether it should go out at all.

Most developers meet the routing kind first. LiteLLM is a well-known open-source example: it puts many providers behind a single OpenAI-style API and handles things like fallbacks and spend tracking. If your main headache is juggling providers, keys, and bills, that's what you want.

Teams running self-hosted models face a slightly different routing problem. When traffic grows across multiple GPU replicas, a gateway has to watch live queue depths and cache states instead of just API rate limits. That kind of workload-aware routing is what makes <a href="https://buoyant.io/use-cases/every-app-model-and-tenant-gets-an-slo/" rel="sponsored">holding LLM inference to latency targets</a> realistic when several apps or tenants share the same cluster.

Security gateways look at a different layer: the content itself. A customer's email address inside a support transcript, an AWS key pasted into a debugging session, a tool call that's about to send a file somewhere it shouldn't. With coding agents in the mix, a human doesn't always type that content. The agent builds the prompt from files, terminal output, and web pages, so sensitive data can end up in a request nobody actually wrote.

Routing gateways are built to pick the right model and keep costs down. Security-focused ones sit in the same spot but answer a different question: what went out, to whom, and whether it should have. [AI gateways such as Formal](https://www.formal.ai/) fall into the second group: Formal sees every prompt, response, and tool call between agents, model providers, and MCP servers, and can allow, block, or rewrite a request, or mask sensitive data before it leaves.

The two aren't mutually exclusive. Plenty of teams run a routing layer for cost and uptime and put policy enforcement in front of it. What matters is knowing which question each layer answers, so nobody assumes the cost dashboard is also keeping secrets out of your prompts.

## How do you mask sensitive data in LLM prompts?

You mask sensitive data in LLM prompts by detecting it in the request before it's sent and replacing it with a placeholder, so the model still gets enough context to do its job without seeing the real value.

The OWASP Top 10 for LLM Applications lists [sensitive information disclosure](https://genai.owasp.org/llmrisk/llm022025-sensitive-information-disclosure/) as LLM02, and its examples are exactly what developers leak most often: personal data, financial details, credentials, and confidential business information. Among its mitigations are tokenization and pattern-based redaction before the data is processed. It also warns that telling the model in the system prompt not to return certain data isn't a reliable control, since prompt injection can get around it.

In practice, you'll pick from three approaches, from simplest to most robust:

1. **Pattern matching.** Regular expressions for anything with a recognizable shape: email addresses, card numbers, API key prefixes, private key headers. Fast and predictable, but blind to anything without a fixed format.
2. **Entity detection.** A named entity recognition model or library that finds names, addresses, and other personal data that regexes miss. Slower, and you'll spend time tuning false positives.
3. **Reversible tokenization.** Replace each value with a stable token like `<EMAIL_1>`, keep the mapping on the gateway, and swap the real values back into the response if the user needs them. The model never sees the original, and the output still makes sense.

Whichever you choose, mask on the way out and inspect on the way back. Responses and tool calls can carry sensitive data too, for example, when a model with database access summarizes a table it just read.

## How do you build a simple AI gateway locally?

You can build a simple AI gateway locally with a reverse proxy that reads each request body, masks anything matching your patterns, and forwards the cleaned request to your provider. Go's standard library covers all of it.

```go
package main

import (
    "bytes"
    "io"
    "log"
    "net/http"
    "net/http/httputil"
    "net/url"
    "os"
    "regexp"
)

var (
    emailRe  = regexp.MustCompile(`[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}`)
    secretRe = regexp.MustCompile(`\b(sk-|ghp_|AKIA)[A-Za-z0-9_-]{16,}`)
)

func mask(b []byte) []byte {
    b = emailRe.ReplaceAll(b, []byte("[EMAIL]"))
    return secretRe.ReplaceAll(b, []byte("[SECRET]"))
}

func main() {
    upstream, err := url.Parse(os.Getenv("UPSTREAM_URL"))
    if err != nil || upstream.Host == "" {
        log.Fatal("set UPSTREAM_URL, e.g. https://api.your-provider.com")
    }

    proxy := &httputil.ReverseProxy{
        Rewrite: func(pr *httputil.ProxyRequest) {
            pr.SetURL(upstream)
        },
    }

    http.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
        body, err := io.ReadAll(http.MaxBytesReader(w, r.Body, 10<<20))
        if err != nil {
            http.Error(w, "request body too large", http.StatusRequestEntityTooLarge)
            return
        }

        clean := mask(body)
        if !bytes.Equal(body, clean) {
            log.Printf("masked sensitive data in %s %s", r.Method, r.URL.Path)
        }

        r.Body = io.NopCloser(bytes.NewReader(clean))
        r.ContentLength = int64(len(clean))
        proxy.ServeHTTP(w, r)
    })

    log.Println("AI gateway listening on 127.0.0.1:8080")
    log.Fatal(http.ListenAndServe("127.0.0.1:8080", nil))
}
```

Start it with your provider's base URL:

```bash
UPSTREAM_URL=https://api.your-provider.com go run main.go
```

Then point your client at `http://127.0.0.1:8080` instead of the provider. With the terminal chat client from the streaming post, that means setting `AIML_CHAT_URL` to the gateway address plus your provider's chat completions path. Streaming keeps working because `httputil.ReverseProxy` flushes `text/event-stream` responses immediately instead of buffering them.

Send a prompt containing `jane.doe@example.com` and the provider receives `[EMAIL]` instead. A few things to know before you rely on it:

- **Regexes miss things.** Treat this as a seatbelt, not a guarantee, and watch the log to see which patterns actually fire.
- **It only checks requests.** Checking responses means hooking into `ModifyResponse`, which gets fiddly with streams because a match can be split across two chunks.
- **Keep it on localhost.** The gateway forwards whatever `Authorization` header your client sends, so don't expose it on a shared network.

## FAQ

### Is an AI gateway the same as an API gateway?

No, an AI gateway is a specialized kind of API gateway that understands LLM traffic: it can read prompts, model names, token counts, and tool calls, not just URLs and HTTP methods. Some API gateway products add these features as plugins.

### Does an AI gateway add latency?

Yes, an AI gateway adds some latency to each request, but a local proxy doing regex checks adds very little next to the time a model takes to answer. Heavier inspection, such as running a detection model on every request, costs more, so measure it with your real traffic.

### Do I need an AI gateway if I only use one model?

No, you don't need an AI gateway to call a single model, but one becomes useful as soon as you want a central log, spend tracking, or rules about which data can be sent, even with one provider.

### What is the difference between an LLM proxy and an LLM gateway?

An LLM proxy and an LLM gateway usually mean the same thing: a service between your app and the model provider. "Gateway" tends to imply extra features on top of forwarding, such as routing rules, budgets, or policy checks.

Start small. Put a local gateway in front of your own experiments, watch what your tools actually send for a week, and you'll know which rules you need (and which kind of gateway) before rolling one out to the team.
