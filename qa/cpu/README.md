# CPU-model protocol replay (#12)

Reused the pinned llama.cpp b12849 CPU server setup from Dreaming Worker
heldout-premise-cpu and compact receipts/resource checks from Model Usage Lab.
GitHub Actions run 46570644484, exact head 60ec27a2ea7bdbd034ead0ad87b9986c2588ba06,
upstream production tree e92b230059a62aaba5b2e549f13bf2eaafe543ad.
Two independent ubuntu-24.04 jobs ran SmolLM2-135M and Qwen2.5-0.5B Q4_K_M,
with fixed Hugging Face revisions, sizes and verified SHA256s, no GPU or remote
inference. See run.sh and the workflow. Both jobs succeeded.

Direct CLI calls to llama-server and captured genuine SSE passed. The capture
proxy buffers the HTTP body without changing SSE bytes; replay uses the same
body, not fresh inference. No claim about live network latency or native
multiline emitter. Qwen captured finish_reason=length (token budget exhausted,
valid protocol termination, not semantic answer completeness); SmolLM2 stop.
Adding a synthetic metadata object to the real terminal event preserves the
result when encoded on one line, but equivalent multiline JSON falsely returns
exit 5/incomplete on both. Removing finish_reason deliberately returns
incomplete (expected negative control). Each replay makes one request.
Native SSE from these models did not reproduce the bug without intervention.

Cache test: two distinct local proxy URL keys forwarding real /v1/models from
the same actual server in each job, shared isolated cache. A barrier delays
the two replies so both CLI processes already read the old snapshot. Both
CLI commands succeed and report the model. Sequential writes retain 2/2 keys;
parallel writes retain 1/2 on both jobs. This confirms lost update with genuine
model-server responses, not an uncontrolled race frequency estimate and not
two different inference server implementations.

The original complete runner artifact manifests were verified before copying
the selected small public experiment receipts (configs and server logs not
retained here). Offline verify:

    python3 qa/cpu/verify_evidence.py qa/cpu/evidence/46570644484/*

This checks SHA256, exact byte replay, JSON equivalence of synthetic framing,
the isolated terminal modification, and recorded result consistency. It
does not rerun inference. The pinned CPU workflow is reproducible on push to
the experiment branch when the relevant files change. No runtime patch.
