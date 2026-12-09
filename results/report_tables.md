## Main results

| model | split | n | n_excluded | accuracy | precision_1 | recall_1 | f1_1 | avg_precision |
|---|---|---|---|---|---|---|---|---|
| Keyword rule | val | 186 | 49 | 0.957 | 0.956 | 0.878 | 0.915 | – |
| TF-IDF + LR | val | 186 | 49 | 0.941 | 0.852 | 0.939 | 0.893 | 0.971 |
| TF-IDF + LR (full text) | val | 186 | 49 | 0.806 | 0.783 | 0.367 | 0.500 | 0.811 |
| DistilBERT | val | 186 | 49 | 0.995 | 0.980 | 1.000 | 0.990 | 1.000 |
| DistilBERT, P>=0.95 threshold | val | 186 | 49 | 0.989 | 0.961 | 1.000 | 0.980 | 1.000 |
| DistilBERT v1 (default hyperparameters) | val | 186 | 49 | 0.898 | 0.759 | 0.898 | 0.822 | 0.949 |
| Keyword rule | test | 201 | 75 | 0.950 | 0.933 | 0.933 | 0.933 | – |
| TF-IDF + LR | test | 201 | 75 | 0.945 | 0.971 | 0.880 | 0.923 | 0.989 |
| TF-IDF + LR (full text) | test | 201 | 75 | 0.851 | 0.909 | 0.667 | 0.769 | 0.891 |
| DistilBERT | test | 201 | 75 | 0.896 | 0.935 | 0.773 | 0.847 | 0.960 |
| DistilBERT, P>=0.95 threshold | test | 201 | 75 | 0.900 | 0.923 | 0.800 | 0.857 | 0.960 |
| DistilBERT v1 (default hyperparameters) | test | 201 | 75 | 0.871 | 0.818 | 0.840 | 0.829 | 0.947 |

## TF-IDF grid (validation F1)

| C | ngrams | class_weight | val_f1 |
|---|---|---|---|
| 10.000 | 1-2 | balanced | 0.893 |
| 10.000 | 1-2 | none | 0.867 |
| 10.000 | 1-1 | none | 0.833 |
| 1.000 | 1-2 | none | 0.824 |
| 1.000 | 1-1 | none | 0.814 |
| 10.000 | 1-1 | balanced | 0.811 |
| 1.000 | 1-2 | balanced | 0.800 |
| 0.100 | 1-1 | balanced | 0.793 |
| 1.000 | 1-1 | balanced | 0.793 |
| 0.100 | 1-2 | balanced | 0.785 |
| 0.100 | 1-1 | none | 0.078 |
| 0.100 | 1-2 | none | 0.000 |

## DistilBERT search (validation F1 over 3 seeds)

| lr | weighting | val_f1_mean | val_f1_std | best_epochs |
|---|---|---|---|---|
| 0.000 | balanced | 0.928 | 0.031 | 5, 7, 4 |
| 0.000 | none | 0.951 | 0.032 | 7, 3, 5 |
| 0.000 | balanced | 0.961 | 0.016 | 6, 5, 4 |
| 0.000 | none | 0.986 | 0.006 | 6, 4, 6 |

## Test breakdowns

| model | subset | accuracy | precision_1 | recall_1 | f1_1 |
|---|---|---|---|---|---|
| Keyword rule | all test (n=201) | 0.950 | 0.933 | 0.933 | 0.933 |
| Keyword rule | hard cases (n=42) | 0.786 | 0.000 | 0.000 | 0.000 |
| Keyword rule | defense/aerospace (n=73) | 0.918 | 0.926 | 0.984 | 0.955 |
| Keyword rule | other (n=128) | 0.969 | 1.000 | 0.636 | 0.778 |
| TF-IDF + LR | all test (n=201) | 0.945 | 0.971 | 0.880 | 0.923 |
| TF-IDF + LR | hard cases (n=42) | 0.905 | – | 0.000 | 0.000 |
| TF-IDF + LR | defense/aerospace (n=73) | 0.945 | 1.000 | 0.938 | 0.968 |
| TF-IDF + LR | other (n=128) | 0.945 | 0.750 | 0.545 | 0.632 |
| DistilBERT | all test (n=201) | 0.896 | 0.935 | 0.773 | 0.847 |
| DistilBERT | hard cases (n=42) | 0.905 | – | 0.000 | 0.000 |
| DistilBERT | defense/aerospace (n=73) | 0.822 | 1.000 | 0.797 | 0.887 |
| DistilBERT | other (n=128) | 0.938 | 0.636 | 0.636 | 0.636 |

## Recall by statement type

| statement type (excluded postings) | n | Keyword rule | TF-IDF + LR | DistilBERT |
|---|---|---|---|---|
| US person / ITAR / export control | 57 | 1.000 | 0.930 | 0.789 |
| citizenship / green card | 8 | 1.000 | 0.875 | 0.875 |
| security clearance | 5 | 0.800 | 1.000 | 1.000 |
| no sponsorship | 1 | 1.000 | 1.000 | 1.000 |
| 'ongoing / permanent basis' | 4 | 0.000 | 0.000 | 0.000 |
