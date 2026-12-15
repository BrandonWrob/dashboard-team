# GPUs: whether, which and how

GPUs are the easiest way to overspend on Azure. Work through these steps in order and stop as soon as one settles the question.

## 1. Does it need a GPU at all?

These do **not**:
- An app that calls GPT, Claude or another model through an API (Azure OpenAI, Foundry, or any hosted endpoint). The provider runs the GPU, and you pay per token.
- Dashboards, web apps and data processing (pandas, SQL).
- Classic machine learning (scikit-learn, XGBoost, LightGBM), for both training on ordinary data and serving predictions.
- Small models for a few users, such as embeddings, small classifiers or small speech models. They often run well enough on CPU. Try CPU first, and only go to a GPU if it's too slow for the user.

A GPU is needed when the app runs a large model itself (a local LLM, image generation, or vision models on many images), or trains deep learning models.

**Before you choose a GPU**, check whether the same model is offered as a pay-per-token serverless deployment in Azure AI Foundry. Many open models (Llama, Mistral, Phi and others) are. For 1–20 users that is usually far cheaper than any GPU, and needs nothing to run.

## 2. How much GPU memory (VRAM) does the model need?

Size by memory, not by GPU speed:

```
VRAM (GB) ≈ parameters (billions) × bytes per parameter × 1.2
bytes per parameter: 16-bit = 2, 8-bit = 1, 4-bit ≈ 0.5
```

Add a few GB on top for long prompts or many users at once.

| Model | 16-bit | 4-bit | Smallest fit |
|---|---|---|---|
| 3–4B (Phi, small Llama) | about 8–10 GB | about 3 GB | T4 (16 GB), or CPU at 4-bit |
| 7–8B | about 17–19 GB | about 5 GB | A10 (24 GB) at 16-bit, or T4 at 4-bit |
| 13–14B | about 32 GB | about 9 GB | T4 or A10 at 4-bit |
| 70B | about 170 GB | about 42 GB | 1× A100 80 GB at 4-bit, otherwise several GPUs |

## 3. How often is it used?

This decides how you pay for it, and it matters more than which GPU you pick.

| Usage | Recommend | Why |
|---|---|---|
| 1–2 people, now and then | Foundry serverless (pay per token) if the model is offered there. Otherwise **Container Apps serverless GPU** (T4 or A100), scaled to zero | You pay per second only while it runs. The trade-off is a cold start of about a minute while the model loads |
| A team, during work hours | A GPU VM with auto-shutdown and a start schedule, or Container Apps serverless GPU with one minimum replica during the day | You don't pay overnight or at weekends |
| Steady use, 24/7 | A GPU VM or a dedicated GPU workload profile. Consider a 1-year reservation only once the usage has held steady for a couple of months | Reservations save money only when it runs all the time |
| Training now and then | An Azure Machine Learning compute cluster with **minimum nodes 0**, on Spot or low-priority VMs if the job can restart | It's billed only while the job runs, and Spot costs a fraction of the list price |

## 4. Which GPU

Pick the smallest that fits the VRAM from step 2.

| Family (VM size example) | GPU | Good for |
|---|---|---|
| NCasT4_v3 (Standard_NC4as_T4_v3) | NVIDIA T4, 16 GB | Entry point: inference with small and 4-bit models, light vision work |
| NVadsA10_v5 (Standard_NV36ads_A10_v5 = a full A10) | NVIDIA A10, 24 GB (smaller sizes get a share of one) | 7–8B models at 16-bit, image generation. Partial sizes are meant for graphics and remote desktops, not models |
| NC_A100_v4 (Standard_NC24ads_A100_v4) | A100, 80 GB | Large models, serious fine-tuning |
| NCads_H100_v5 (NC40ads_H100_v5) | H100 NVL, 94 GB | Very large models. Rarely justified for a team tool |
| ND H100 v5 and newer ND sizes | 8× H100 or newer | Large-scale training. Not for small teams |

Container Apps serverless GPUs come in T4 and A100 sizes. Price all of these with `scripts/azure_price.py` (see `costs.md`); don't rank them from memory. The bigger GPU isn't always the dearer one: in December 2026, in eastus, a full-A10 VM (NV36ads, with 36 vCPUs) cost about $3.20 an hour against about $3.67 for one A100 VM, and a serverless A100 on Container Apps cost about $1.90 per hour of use. Compare the cost per hour of use, not the cost per month at 730 hours, unless the GPU really runs all the time.

## 5. Before you promise it

- **Quota.** Many subscriptions have a GPU quota of 0 until someone requests more, and approval can take days. Check it with `az vm list-usage --location <region> -o table` (look for the family name). Request more in the portal under Quotas: listing doesn't request anything. Container Apps serverless GPUs have their own quota, separate from VM quota. Check how to request it on Microsoft Learn.
- **Region.** Not every GPU is offered in every region. Check with `az vm list-skus --location <region> --size Standard_NC --output table`. Any restriction shows in the last column.
- **Cost guard.** Set auto-shutdown on VMs. Use scale to zero or minimum nodes 0 everywhere else, and add a budget alert. A forgotten A100 VM runs into thousands of dollars a month.
