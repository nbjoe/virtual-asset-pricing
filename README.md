# Virtual asset price stability

[中文说明](README.zh-CN.md) · [Research manuscript in Chinese](paper/study-zh.pdf) · [Weekly price data](data/manifest.csv) · [Results](results)

How do changes in trading rules affect the prices of virtual items? This undergraduate study examines CS2 items and cryptocurrency markets using weekly prices, event windows and drawdowns.

## Why I’m sharing this project

After finishing the first draft, I emailed a professor for advice on revising the paper and submitting it for publication. I never heard back, so I put the draft aside. When I picked it up again to prepare a submission, I found that someone else had already published a similar study. I decided to leave the paper unpublished and treat the project as a chance to learn how to do research.

I learned a lot from cleaning the price data and checking the results repeatedly. I’m sharing the manuscript, data, code and results so that anyone interested can reproduce the analysis or take it further.

## A result to inspect

After the October 2025 trade-up update, the median price change for knives was about −38% in the simple before/after comparison. The mean cumulative abnormal return (CAR) for knives is much more sensitive to outliers. These measures use different windows and samples.

| CS2 sample | Items |
| --- | ---: |
| Four categories with price history | 31,048 |
| Descriptive statistics | 29,007 |
| Prices before and after the trade-up update | 21,947 |
| Baseline CAR for the update | 21,700 |

[Price changes](results/崩盘分析结果_全量.csv) · [Baseline and window checks](results/稳健性检验_CAR.csv) · [Subgroups](results/异质性分析_稀有度.csv)

## Reproduction

Run from the repository root in a fresh Python 3.12 environment. The scripts read compressed CSVs directly and write to `output/`. Crypto plots use Chinese fonts such as SimHei. A missing font can affect chart labels.

```sh
python -m pip install -r requirements.txt
python -X utf8 src/market.py
python -X utf8 src/event_study.py
python -X utf8 src/crypto.py
python -X utf8 src/verify.py
```

The check compares seven CSVs with the archived research outputs and verifies the SHA-256 digest of each decompressed input. The manuscript also contains qualitative discussion and manually prepared figures outside this pipeline.

## Data and interpretation

- Weekly OHLC snapshots come from [SteamDT](https://doc.steamdt.com/) and [Yahoo Finance](https://finance.yahoo.com/). CS2 item names are market identifiers. Times are Unix seconds in the main analysis. File coverage varies. The inventory includes supplementary and overlapping series. Use only 刀具, 手套, 枪械皮肤 and 贴纸 for the four-category panel.
- `market.py` compares the last pre-event close with the last of up to four observations from the event onward. The price correlation matrix aligns exact timestamps. Blank cells can occur where trading calendars differ.
- `event_study.py` estimates mean returns from week −16 up to but excluding week −4, with at least four returns. It sums available abnormal returns between −4 and +4 weeks, inclusive. The code does not enforce complete windows as described in the manuscript. The long event window overlaps the estimation period. Group labels use name patterns as a proxy for rarity.
- CAR is an arithmetic sum of abnormal returns, not a compounded holding-period return. Sparse quotes and extreme observations affect means. The estimates are descriptive. Third-party data retain their respective source terms.
