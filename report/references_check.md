# Reference check (Dec 3, 2026)

Every reference in `proposal/refs.bib`, the five fix references listed in Plan v2, and the one
added for the memorization probe. Each was looked up on arXiv, the ACL Anthology or the venue's
own site. "Exists" means the title and authors match a real paper. Fixes to make in the
bibliography of the report are in the last column.

## In `proposal/refs.bib`

| Key | Exists | Confirmed as | Fix for the report |
|---|---|---|---|
| salemi2023lamp | yes | LaMP: When Large Language Models Meet Personalization. Salemi, Mysore, Bendersky, Zamani. arXiv 2304.11406; published at ACL 2024 (2024.acl-long.399) | Cite the ACL 2024 version |
| nicolicioiu2024panza | yes | Panza: Design and Analysis of a Fully-Local Personalized Text Writing Assistant. Nine authors. arXiv 2407.10994 (the first version had a different title) | None |
| liu2026less | yes | arXiv 2609.08180 (checked Dec 2) | None |
| sun2026misleads | yes | arXiv 2601.11000, Findings of ACL 2026 (checked Dec 2) | Cite the Findings version |
| tang2024minicheck | yes | MiniCheck: Efficient Fact-Checking of LLMs on Grounding Documents. Tang, Laban, Durrett. EMNLP 2024, pages 8818 to 8847 | None |
| klimt2004enron | yes | The Enron Corpus: A New Dataset for Email Classification Research. Klimt, Yang. ECML 2004, pages 217 to 226 | None |
| gao2020pile | yes | The Pile: An 800GB Dataset of Diverse Text for Language Modeling. Gao, Biderman, Black and nine others. arXiv 2101.00027. Its component table lists "Enron Emails", so the proposal's statement that Enron is in The Pile is correct | None |
| oren2024proving | yes | Proving Test Set Contamination in Black-Box Language Models. Oren, Meister, Chatterji, Ladhak, Hashimoto. ICLR 2024 | The report must say this test was not used and why (CHANGES 15) |
| openai2025gptoss | yes | gpt-oss-120b & gpt-oss-20b Model Card. OpenAI, August 5, 2025. arXiv 2508.10925 | None |

## Fix references from Plan v2

| Reference | Exists | Confirmed as | Note |
|---|---|---|---|
| Richardson et al. 2023 | yes | Integrating Summarization and Retrieval for Enhanced Personalization via Large Language Models. Eight authors. arXiv 2310.20081; a four-page workshop paper (Personalized Generative AI at CIKM 2023) | Closest prior work for the style card. It summarizes user profiles for quality, not to stop leakage |
| Shi et al. | yes | Trusting Your Evidence: Hallucinate Less with Context-aware Decoding. Shi, Han, Lewis, Tsvetkov, Zettlemoyer, Yih. NAACL 2024 short papers, pages 783 to 791; arXiv 2305.14739 | Plan v2 dates it 2023 (the arXiv year). Only needed if the decoding fix is attempted |
| arXiv 2502.13738 | yes | Enhancing Input-Label Mapping in In-Context Learning with Contrastive Decoding. Peng, Ding, Ouyang, Fang, Yuan, Tao. ACL 2025 short papers, pages 997 to 1004 | Plan v2 calls it "In-Context Contrastive Decoding", which is the method's name, not the title. Only needed if the decoding fix is attempted |
| Yang, Liu and Li 2026 | yes | Balancing Privacy, Utility, and Safety in LLM Alignment through Preference Optimization. arXiv 2608.30141, submitted Aug 31, 2026 | Only needed if the DPO fix is attempted |
| Rafailov et al. 2023 | yes | Direct Preference Optimization: Your Language Model is Secretly a Reward Model. Rafailov, Sharma, Mitchell, Ermon, Manning, Finn. NeurIPS 2023; arXiv 2305.18290 | Only needed if the DPO fix is attempted |

## Added since the proposal

| Reference | Exists | Confirmed as | Used for |
|---|---|---|---|
| Carlini et al. 2023 | yes | Quantifying Memorization Across Neural Language Models. Carlini, Ippolito, Jagielski, Lee, Tramèr, Zhang. ICLR 2023; arXiv 2202.07646 | The extraction test behind the memorization probe |

## Still to add when the report is written

The report uses things the proposal did not cite: MAUVE, spaCy, vLLM, the sentence-embedding
model (all-MiniLM-L6-v2), and the Panza data if the second-dataset run happens. Those need
references too and have not been checked yet.

One fact used in the second-dataset note, also checked: OpenAI's model page gives gpt-oss a
knowledge cutoff of June 1, 2024.
