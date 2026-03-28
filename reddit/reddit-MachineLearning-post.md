# Reddit Post Draft — r/MachineLearning

**Title:** [D] Interesting finding: fine-tuning small models still beats RAG for domain-specific tasks — our benchmarks

**Body:**

Sharing some results that surprised me. We ran a comparison for a legal document analysis use case:

**Setup:**
- Base model: Llama 3.1 8B
- RAG: Same model + vector DB with 50K legal documents
- Fine-tuned: Same model, LoRA on 5K labeled examples

**Results:**
- RAG accuracy: 72% on domain-specific classification
- Fine-tuned accuracy: 89% on same task
- Fine-tuned + RAG: 91% (marginal improvement)

The fine-tuned model also had 3x lower latency since it doesn't need the retrieval step.

**Key takeaway:** For well-defined, domain-specific tasks with enough training data, fine-tuning a smaller model is still incredibly effective. RAG shines when your knowledge base changes frequently or you need traceability.

The "just use RAG" advice that's everywhere right now is oversimplified. It depends heavily on your use case, data stability, and latency requirements.

I put together a more detailed comparison with code snippets on [hashqy.com](https://hashqy.com) for anyone who wants to replicate these benchmarks.

Has anyone else found similar results? I'm curious about other domains where fine-tuning still has a clear edge.

---

*Full article: [hashqy.com](https://hashqy.com)*
