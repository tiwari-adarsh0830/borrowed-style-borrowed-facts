# Reference check (Dec 3, 2026; tools and metrics added Dec 5)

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

## Tools, models and metrics the report uses (looked up Dec 5, 2026)

The proposal did not cite these. Each was looked up on the venue's site, arXiv, the ACL Anthology
or Zenodo, except where the last column says otherwise.

| Reference | Exists | Confirmed as | Used for |
|---|---|---|---|
| MAUVE | yes | MAUVE: Measuring the Gap Between Neural Text and Human Text using Divergence Frontiers. Pillutla, Swayamdipta, Zellers, Thickstun, Welleck, Choi, Harchaoui. NeurIPS 2021 (Advances in Neural Information Processing Systems 34); arXiv 2102.01454 | The distribution-level style measure (CHANGES 14). Features in this project: gpt2-large |
| vLLM | yes | Efficient Memory Management for Large Language Model Serving with PagedAttention. Kwon, Li, Zhuang, Sheng, Zheng, Yu, Gonzalez, Zhang, Stoica. SOSP 2023; doi 10.1145/3600006.3613165; arXiv 2309.06180 | Serving gpt-oss and Qwen for generation (version 0.30.0) |
| Sentence-BERT | yes | Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks. Reimers, Gurevych. EMNLP-IJCNLP 2019, pages 3982 to 3992; arXiv 1908.10084 | The sentence-transformers library behind semantic retrieval |
| MiniLM | yes | MiniLM: Deep Self-Attention Distillation for Task-Agnostic Compression of Pre-Trained Transformers. Wang, Wei, Dong, Bao, Yang, Zhou. NeurIPS 2020; arXiv 2002.10957 | The model family of the embedding model `sentence-transformers/all-MiniLM-L6-v2` (that this model is built on a MiniLM checkpoint is from its model card as remembered, not looked up) |
| spaCy | yes | spaCy: Industrial-strength Natural Language Processing in Python. Honnibal, Montani, Van Landeghem, Boyd. 2020. Zenodo, doi 10.5281/zenodo.1212303 (software; the DOI stands for all versions) | The tagger inside the detector and the masker. Give the version in the text: spaCy 3.8.18 with `en_core_web_sm` 3.8.0 |
| Qwen2.5 | yes | Qwen2.5 Technical Report. Qwen Team (An Yang and 40 other authors). arXiv 2412.15115, December 2024 | The small model of both stretch goals (Qwen2.5-7B-Instruct) |
| LoRA | yes | LoRA: Low-Rank Adaptation of Large Language Models. Hu, Shen, Wallis, Allen-Zhu, Li, Wang, Wang, Chen. arXiv 2106.09685 | The per-user adapters. Its venue, ICLR 2022, is from memory and was not confirmed in this lookup |
| Panza data | yes | The Panza paper above (nicolicioiu2024panza); the emails come from its repository, `github.com/IST-DASLab/PanzaMail`, folder `data/` (`report/second_dataset_note.md`) | The second dataset. Not looked up again on Dec 5 |

## Not looked up yet

Written from memory. Each needs a lookup before it goes into the bibliography; none is needed
unless the report cites it.

- PEFT, the library used to train the adapters (Mangrulkar and others, 2022, software).
- Transformers, the library (Wolf and others, EMNLP 2020 system demonstrations).
- Nucleus sampling: Holtzman, Buys, Du, Forbes, Choi, "The Curious Case of Neural Text
  Degeneration", ICLR 2020 (the one sampling run of CHANGES 11).
- GPT-2, the feature model for MAUVE (Radford and others, 2019).
- Flan-T5, the model inside the MiniCheck checker that was used (Chung and others, 2022).
- Statistics: Cohen 1960 (kappa), Wilson 1927 (the interval used for audit precision and for the
  labels of CHANGES 25), McNemar 1947 (dev-set tests and the masking check). If the report
  puts a word on a kappa value ("fair", "moderate"), the scale it takes the word from needs a
  citation too (Landis and Koch 1977 is the common one); CHANGES uses this project's own bars
  instead (0.4 for the judge, 0.6 for the signature rule).

One fact used in the second-dataset note, also checked: OpenAI's model page gives gpt-oss a
knowledge cutoff of June 1, 2024.
