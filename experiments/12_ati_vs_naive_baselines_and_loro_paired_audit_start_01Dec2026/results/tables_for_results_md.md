## Meta-prediction MAE

| Split | n | Metric | Predictor | MAE | lo | hi | RMSE | Spearman | Pearson | ICC(A,1) |
|---|---|---|---|---|---|---|---|---|---|---|
| exp07_test | 18 | RPS | ATI_cal_rps | 0.0077 | 0.0042 | 0.0122 | 0.0116 | 0.6760 | 0.8359 | 0.8394 |
| exp07_test | 18 | RPS | CONST_mean_rps | 0.0200 | 0.0163 | 0.0233 | 0.0214 | NA | NA | NA |
| exp07_test | 18 | RPS | CONST_median_q_rps | 0.0188 | 0.0114 | 0.0265 | 0.0250 | NA | NA | NA |
| exp07_test | 18 | RPS | RHO_ols_rps | 0.0094 | 0.0074 | 0.0118 | 0.0105 | 0.8638 | 0.8767 | 0.8278 |
| exp07_test | 18 | RPS | ICC_ols_rps | 0.0044 | 0.0030 | 0.0060 | 0.0055 | 0.9030 | 0.9655 | 0.9609 |
| exp07_test | 18 | CE | ATI_cal_ce | 0.0460 | 0.0259 | 0.0705 | 0.0669 | 0.6821 | 0.8259 | 0.8282 |
| exp07_test | 18 | CE | CONST_mean_ce | 0.1118 | 0.0889 | 0.1325 | 0.1215 | NA | NA | NA |
| exp07_test | 18 | CE | CONST_median_q_ce | 0.1079 | 0.0630 | 0.1531 | 0.1451 | NA | NA | NA |
| exp07_test | 18 | CE | RHO_ols_ce | 0.0552 | 0.0445 | 0.0680 | 0.0604 | 0.8535 | 0.8747 | 0.8225 |
| exp07_test | 18 | CE | ICC_ols_ce | 0.0278 | 0.0185 | 0.0387 | 0.0356 | 0.9051 | 0.9547 | 0.9491 |
| exp07_test | 18 | TVD | ATI_cal_tvd | 0.0161 | 0.0092 | 0.0250 | 0.0238 | 0.6718 | 0.8594 | 0.8651 |
| exp07_test | 18 | TVD | CONST_mean_tvd | 0.0454 | 0.0373 | 0.0527 | 0.0484 | NA | NA | NA |
| exp07_test | 18 | TVD | CONST_median_q_tvd | 0.0411 | 0.0257 | 0.0567 | 0.0535 | NA | NA | NA |
| exp07_test | 18 | TVD | RHO_ols_tvd | 0.0211 | 0.0154 | 0.0276 | 0.0248 | 0.8184 | 0.8607 | 0.8060 |
| exp07_test | 18 | TVD | ICC_ols_tvd | 0.0087 | 0.0055 | 0.0122 | 0.0112 | 0.9381 | 0.9747 | 0.9678 |
| exp07_test_unseen_weights | 16 | RPS | ATI_cal_rps | 0.0083 | 0.0044 | 0.0131 | 0.0122 | 0.6412 | 0.8239 | 0.8278 |
| exp07_test_unseen_weights | 16 | RPS | CONST_mean_rps | 0.0196 | 0.0157 | 0.0233 | 0.0211 | NA | NA | NA |
| exp07_test_unseen_weights | 16 | RPS | CONST_median_q_rps | 0.0207 | 0.0128 | 0.0289 | 0.0265 | NA | NA | NA |
| exp07_test_unseen_weights | 16 | RPS | RHO_ols_rps | 0.0097 | 0.0076 | 0.0123 | 0.0108 | 0.8441 | 0.8686 | 0.8243 |
| exp07_test_unseen_weights | 16 | RPS | ICC_ols_rps | 0.0046 | 0.0031 | 0.0063 | 0.0057 | 0.8941 | 0.9634 | 0.9596 |
| exp07_test_unseen_weights | 16 | CE | ATI_cal_ce | 0.0495 | 0.0276 | 0.0751 | 0.0705 | 0.6294 | 0.8135 | 0.8161 |
| exp07_test_unseen_weights | 16 | CE | CONST_mean_ce | 0.1089 | 0.0853 | 0.1326 | 0.1197 | NA | NA | NA |
| exp07_test_unseen_weights | 16 | CE | CONST_median_q_ce | 0.1192 | 0.0730 | 0.1669 | 0.1538 | NA | NA | NA |
| exp07_test_unseen_weights | 16 | CE | RHO_ols_ce | 0.0568 | 0.0458 | 0.0697 | 0.0622 | 0.8294 | 0.8666 | 0.8192 |
| exp07_test_unseen_weights | 16 | CE | ICC_ols_ce | 0.0292 | 0.0192 | 0.0405 | 0.0371 | 0.9029 | 0.9512 | 0.9468 |
| exp07_test_unseen_weights | 16 | TVD | ATI_cal_tvd | 0.0169 | 0.0092 | 0.0265 | 0.0250 | 0.6559 | 0.8514 | 0.8580 |
| exp07_test_unseen_weights | 16 | TVD | CONST_mean_tvd | 0.0445 | 0.0360 | 0.0527 | 0.0478 | NA | NA | NA |
| exp07_test_unseen_weights | 16 | TVD | CONST_median_q_tvd | 0.0451 | 0.0281 | 0.0624 | 0.0567 | NA | NA | NA |
| exp07_test_unseen_weights | 16 | TVD | RHO_ols_tvd | 0.0216 | 0.0157 | 0.0285 | 0.0256 | 0.8088 | 0.8514 | 0.8022 |
| exp07_test_unseen_weights | 16 | TVD | ICC_ols_tvd | 0.0090 | 0.0056 | 0.0127 | 0.0116 | 0.9265 | 0.9727 | 0.9667 |
| prospective_exps10_11_ge | 4 | RPS | ATI_cal_rps | 0.0200 | 0.0052 | 0.0405 | 0.0271 | 0.4000 | 0.9237 | 0.7213 |
| prospective_exps10_11_ge | 4 | RPS | CONST_mean_rps | 0.0197 | 0.0132 | 0.0232 | 0.0205 | NA | NA | NA |
| prospective_exps10_11_ge | 4 | RPS | CONST_median_q_rps | 0.0147 | 0.0016 | 0.0338 | 0.0229 | NA | NA | NA |
| prospective_exps10_11_ge | 4 | RPS | RHO_ols_rps | 0.0074 | 0.0026 | 0.0128 | 0.0091 | 0.8000 | 0.9957 | 0.8559 |
| prospective_exps10_11_ge | 4 | RPS | ICC_ols_rps | 0.0022 | 0.0018 | 0.0025 | 0.0022 | 1.0000 | 0.9954 | 0.9948 |
| prospective_exps10_11_ge | 4 | CE | ATI_cal_ce | 0.1208 | 0.0274 | 0.2521 | 0.1684 | 0.4000 | 0.9137 | 0.6862 |
| prospective_exps10_11_ge | 4 | CE | CONST_mean_ce | 0.1077 | 0.0663 | 0.1310 | 0.1135 | NA | NA | NA |
| prospective_exps10_11_ge | 4 | CE | CONST_median_q_ce | 0.0852 | 0.0047 | 0.1914 | 0.1323 | NA | NA | NA |
| prospective_exps10_11_ge | 4 | CE | RHO_ols_ce | 0.0434 | 0.0213 | 0.0703 | 0.0508 | 0.8000 | 0.9915 | 0.8552 |
| prospective_exps10_11_ge | 4 | CE | ICC_ols_ce | 0.0150 | 0.0126 | 0.0180 | 0.0153 | 1.0000 | 0.9906 | 0.9920 |
| prospective_exps10_11_ge | 4 | TVD | ATI_cal_tvd | 0.0174 | 0.0026 | 0.0357 | 0.0249 | 0.4000 | 0.8302 | 0.8513 |
| prospective_exps10_11_ge | 4 | TVD | CONST_mean_tvd | 0.0368 | 0.0212 | 0.0487 | 0.0397 | NA | NA | NA |
| prospective_exps10_11_ge | 4 | TVD | CONST_median_q_tvd | 0.0338 | 0.0074 | 0.0691 | 0.0476 | NA | NA | NA |
| prospective_exps10_11_ge | 4 | TVD | RHO_ols_tvd | 0.0143 | 0.0046 | 0.0242 | 0.0178 | 0.8000 | 0.9731 | 0.8675 |
| prospective_exps10_11_ge | 4 | TVD | ICC_ols_tvd | 0.0085 | 0.0059 | 0.0114 | 0.0090 | 1.0000 | 0.9800 | 0.9801 |
| prospective_exps10_11_gt | 4 | RPS | ATI_cal_rps | 0.0168 | 0.0100 | 0.0235 | 0.0181 | 0.4000 | 0.9540 | 0.8330 |
| prospective_exps10_11_gt | 4 | RPS | CONST_mean_rps | 0.0197 | 0.0132 | 0.0232 | 0.0205 | NA | NA | NA |
| prospective_exps10_11_gt | 4 | RPS | CONST_median_q_rps | 0.0147 | 0.0016 | 0.0338 | 0.0229 | NA | NA | NA |
| prospective_exps10_11_gt | 4 | RPS | RHO_ols_rps | 0.0074 | 0.0026 | 0.0128 | 0.0091 | 0.8000 | 0.9957 | 0.8559 |
| prospective_exps10_11_gt | 4 | RPS | ICC_ols_rps | 0.0022 | 0.0018 | 0.0025 | 0.0022 | 1.0000 | 0.9954 | 0.9948 |
| prospective_exps10_11_gt | 4 | CE | ATI_cal_ce | 0.1032 | 0.0521 | 0.1544 | 0.1160 | 0.4000 | 0.9410 | 0.8018 |
| prospective_exps10_11_gt | 4 | CE | CONST_mean_ce | 0.1077 | 0.0663 | 0.1310 | 0.1135 | NA | NA | NA |
| prospective_exps10_11_gt | 4 | CE | CONST_median_q_ce | 0.0852 | 0.0047 | 0.1914 | 0.1323 | NA | NA | NA |
| prospective_exps10_11_gt | 4 | CE | RHO_ols_ce | 0.0434 | 0.0213 | 0.0703 | 0.0508 | 0.8000 | 0.9915 | 0.8552 |
| prospective_exps10_11_gt | 4 | CE | ICC_ols_ce | 0.0150 | 0.0126 | 0.0180 | 0.0153 | 1.0000 | 0.9906 | 0.9920 |
| prospective_exps10_11_gt | 4 | TVD | ATI_cal_tvd | 0.0446 | 0.0276 | 0.0617 | 0.0484 | 0.2000 | 0.8866 | 0.4915 |
| prospective_exps10_11_gt | 4 | TVD | CONST_mean_tvd | 0.0368 | 0.0212 | 0.0487 | 0.0397 | NA | NA | NA |
| prospective_exps10_11_gt | 4 | TVD | CONST_median_q_tvd | 0.0338 | 0.0074 | 0.0691 | 0.0476 | NA | NA | NA |
| prospective_exps10_11_gt | 4 | TVD | RHO_ols_tvd | 0.0143 | 0.0046 | 0.0242 | 0.0178 | 0.8000 | 0.9731 | 0.8675 |
| prospective_exps10_11_gt | 4 | TVD | ICC_ols_tvd | 0.0085 | 0.0059 | 0.0114 | 0.0090 | 1.0000 | 0.9800 | 0.9801 |
| exp07_lomfo_cv_infold_refit | 56 | RPS | ATI_cal_rps | 0.0087 | 0.0073 | 0.0106 | 0.0115 | 0.7478 | 0.8110 | 0.7988 |
| exp07_lomfo_cv_infold_refit | 56 | RPS | CONST_mean_rps | 0.0187 | 0.0170 | 0.0202 | 0.0199 | -0.2361 | -0.2547 | -0.0273 |
| exp07_lomfo_cv_infold_refit | 56 | RPS | CONST_median_q_rps | 0.0225 | 0.0195 | 0.0264 | 0.0287 | -0.1552 | -0.1324 | -0.0046 |
| exp07_lomfo_cv_infold_refit | 56 | RPS | RHO_ols_rps | 0.0092 | 0.0081 | 0.0107 | 0.0105 | 0.8999 | 0.8458 | 0.8404 |
| exp07_lomfo_cv_infold_refit | 56 | RPS | ICC_ols_rps | 0.0036 | 0.0027 | 0.0044 | 0.0054 | 0.9506 | 0.9610 | 0.9609 |
| exp07_lomfo_cv_infold_refit | 56 | CE | ATI_cal_ce | 0.0515 | 0.0427 | 0.0634 | 0.0684 | 0.7403 | 0.7911 | 0.7753 |
| exp07_lomfo_cv_infold_refit | 56 | CE | CONST_mean_ce | 0.1057 | 0.0966 | 0.1141 | 0.1134 | -0.2123 | -0.2540 | -0.0269 |
| exp07_lomfo_cv_infold_refit | 56 | CE | CONST_median_q_ce | 0.1283 | 0.1116 | 0.1511 | 0.1639 | -0.1537 | 0.0077 | 0.0002 |
| exp07_lomfo_cv_infold_refit | 56 | CE | RHO_ols_ce | 0.0535 | 0.0451 | 0.0641 | 0.0617 | 0.9016 | 0.8342 | 0.8274 |
| exp07_lomfo_cv_infold_refit | 56 | CE | ICC_ols_ce | 0.0229 | 0.0169 | 0.0289 | 0.0367 | 0.9558 | 0.9445 | 0.9438 |
| exp07_lomfo_cv_infold_refit | 56 | TVD | ATI_cal_tvd | 0.0196 | 0.0176 | 0.0222 | 0.0252 | 0.7608 | 0.8110 | 0.7985 |
| exp07_lomfo_cv_infold_refit | 56 | TVD | CONST_mean_tvd | 0.0409 | 0.0358 | 0.0459 | 0.0438 | -0.1806 | -0.2538 | -0.0272 |
| exp07_lomfo_cv_infold_refit | 56 | TVD | CONST_median_q_tvd | 0.0488 | 0.0433 | 0.0562 | 0.0613 | -0.1445 | -0.0514 | -0.0016 |
| exp07_lomfo_cv_infold_refit | 56 | TVD | RHO_ols_tvd | 0.0197 | 0.0173 | 0.0222 | 0.0233 | 0.8660 | 0.8429 | 0.8375 |
| exp07_lomfo_cv_infold_refit | 56 | TVD | ICC_ols_tvd | 0.0075 | 0.0063 | 0.0089 | 0.0093 | 0.9650 | 0.9764 | 0.9764 |

## Paired

| Split | Metric | A | B | MAE A | MAE B | dMAE | lo | hi | p | ratio | wins | beats CI | beats n=4 rule |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| exp07_test | RPS | ATI_cal_rps | CONST_mean_rps | 0.0077 | 0.0200 | -0.0123 | -0.0181 | -0.0053 | 0.0036 | 0.3836 | 14 | yes | NA |
| exp07_test | RPS | ATI_cal_rps | CONST_median_q_rps | 0.0077 | 0.0188 | -0.0112 | -0.0190 | -0.0039 | 0.0176 | 0.4076 | 12 | yes | NA |
| exp07_test | RPS | ATI_cal_rps | RHO_ols_rps | 0.0077 | 0.0094 | -0.0017 | -0.0060 | 0.0031 | 0.4761 | 0.8174 | 13 | no | NA |
| exp07_test | RPS | ATI_cal_rps | ICC_ols_rps | 0.0077 | 0.0044 | 0.0033 | 0.0003 | 0.0070 | 0.0532 | 1.7377 | 7 | no | NA |
| exp07_test | CE | ATI_cal_ce | CONST_mean_ce | 0.0460 | 0.1118 | -0.0657 | -0.1002 | -0.0251 | 0.0066 | 0.4119 | 14 | yes | NA |
| exp07_test | CE | ATI_cal_ce | CONST_median_q_ce | 0.0460 | 0.1079 | -0.0618 | -0.1078 | -0.0198 | 0.0234 | 0.4267 | 10 | yes | NA |
| exp07_test | CE | ATI_cal_ce | RHO_ols_ce | 0.0460 | 0.0552 | -0.0091 | -0.0334 | 0.0175 | 0.4945 | 0.8342 | 12 | no | NA |
| exp07_test | CE | ATI_cal_ce | ICC_ols_ce | 0.0460 | 0.0278 | 0.0182 | 0.0017 | 0.0389 | 0.0540 | 1.6531 | 6 | no | NA |
| exp07_test | TVD | ATI_cal_tvd | CONST_mean_tvd | 0.0161 | 0.0454 | -0.0293 | -0.0409 | -0.0143 | 0.0020 | 0.3547 | 16 | yes | NA |
| exp07_test | TVD | ATI_cal_tvd | CONST_median_q_tvd | 0.0161 | 0.0411 | -0.0250 | -0.0423 | -0.0083 | 0.0194 | 0.3924 | 12 | yes | NA |
| exp07_test | TVD | ATI_cal_tvd | RHO_ols_tvd | 0.0161 | 0.0211 | -0.0050 | -0.0142 | 0.0056 | 0.3371 | 0.7633 | 12 | no | NA |
| exp07_test | TVD | ATI_cal_tvd | ICC_ols_tvd | 0.0161 | 0.0087 | 0.0074 | 0.0017 | 0.0150 | 0.0214 | 1.8539 | 6 | no | NA |
| exp07_test_unseen_weights | RPS | ATI_cal_rps | CONST_mean_rps | 0.0083 | 0.0196 | -0.0113 | -0.0180 | -0.0039 | 0.0128 | 0.4221 | 12 | yes | NA |
| exp07_test_unseen_weights | RPS | ATI_cal_rps | CONST_median_q_rps | 0.0083 | 0.0207 | -0.0125 | -0.0211 | -0.0044 | 0.0222 | 0.3987 | 11 | yes | NA |
| exp07_test_unseen_weights | RPS | ATI_cal_rps | RHO_ols_rps | 0.0083 | 0.0097 | -0.0014 | -0.0062 | 0.0035 | 0.5915 | 0.8527 | 11 | no | NA |
| exp07_test_unseen_weights | RPS | ATI_cal_rps | ICC_ols_rps | 0.0083 | 0.0046 | 0.0036 | 0.0006 | 0.0076 | 0.0530 | 1.7835 | 6 | no | NA |
| exp07_test_unseen_weights | CE | ATI_cal_ce | CONST_mean_ce | 0.0495 | 0.1089 | -0.0594 | -0.0972 | -0.0170 | 0.0186 | 0.4544 | 12 | yes | NA |
| exp07_test_unseen_weights | CE | ATI_cal_ce | CONST_median_q_ce | 0.0495 | 0.1192 | -0.0697 | -0.1199 | -0.0225 | 0.0252 | 0.4152 | 9 | yes | NA |
| exp07_test_unseen_weights | CE | ATI_cal_ce | RHO_ols_ce | 0.0495 | 0.0568 | -0.0073 | -0.0340 | 0.0197 | 0.6231 | 0.8714 | 10 | no | NA |
| exp07_test_unseen_weights | CE | ATI_cal_ce | ICC_ols_ce | 0.0495 | 0.0292 | 0.0203 | 0.0032 | 0.0421 | 0.0492 | 1.6944 | 5 | no | NA |
| exp07_test_unseen_weights | TVD | ATI_cal_tvd | CONST_mean_tvd | 0.0169 | 0.0445 | -0.0276 | -0.0402 | -0.0110 | 0.0056 | 0.3794 | 14 | yes | NA |
| exp07_test_unseen_weights | TVD | ATI_cal_tvd | CONST_median_q_tvd | 0.0169 | 0.0451 | -0.0282 | -0.0476 | -0.0095 | 0.0238 | 0.3748 | 11 | yes | NA |
| exp07_test_unseen_weights | TVD | ATI_cal_tvd | RHO_ols_tvd | 0.0169 | 0.0216 | -0.0048 | -0.0150 | 0.0060 | 0.4199 | 0.7804 | 10 | no | NA |
| exp07_test_unseen_weights | TVD | ATI_cal_tvd | ICC_ols_tvd | 0.0169 | 0.0090 | 0.0079 | 0.0019 | 0.0160 | 0.0274 | 1.8784 | 5 | no | NA |
| prospective_exps10_11_ge | RPS | ATI_cal_rps | CONST_mean_rps | 0.0200 | 0.0197 | 0.0004 | -0.0162 | 0.0176 | 1.0000 | 1.0195 | 2 | no | no |
| prospective_exps10_11_ge | RPS | ATI_cal_rps | CONST_median_q_rps | 0.0200 | 0.0147 | 0.0053 | 0.0008 | 0.0096 | 0.2500 | 1.3613 | 1 | no | no |
| prospective_exps10_11_ge | RPS | ATI_cal_rps | RHO_ols_rps | 0.0200 | 0.0074 | 0.0127 | -0.0010 | 0.0276 | 0.3750 | 2.7143 | 1 | no | no |
| prospective_exps10_11_ge | RPS | ATI_cal_rps | ICC_ols_rps | 0.0200 | 0.0022 | 0.0179 | 0.0030 | 0.0385 | 0.2500 | 9.2707 | 1 | no | no |
| prospective_exps10_11_ge | CE | ATI_cal_ce | CONST_mean_ce | 0.1208 | 0.1077 | 0.0131 | -0.0951 | 0.1256 | 1.0000 | 1.1215 | 2 | no | no |
| prospective_exps10_11_ge | CE | ATI_cal_ce | CONST_median_q_ce | 0.1208 | 0.0852 | 0.0356 | 0.0083 | 0.0628 | 0.2500 | 1.4172 | 1 | no | no |
| prospective_exps10_11_ge | CE | ATI_cal_ce | RHO_ols_ce | 0.1208 | 0.0434 | 0.0773 | -0.0113 | 0.1817 | 0.3750 | 2.7799 | 1 | no | no |
| prospective_exps10_11_ge | CE | ATI_cal_ce | ICC_ols_ce | 0.1208 | 0.0150 | 0.1057 | 0.0110 | 0.2400 | 0.2500 | 8.0418 | 1 | no | no |
| prospective_exps10_11_ge | TVD | ATI_cal_tvd | CONST_mean_tvd | 0.0174 | 0.0368 | -0.0194 | -0.0461 | 0.0145 | 0.3750 | 0.4733 | 3 | no | yes |
| prospective_exps10_11_ge | TVD | ATI_cal_tvd | CONST_median_q_tvd | 0.0174 | 0.0338 | -0.0163 | -0.0610 | 0.0134 | 0.8750 | 0.5161 | 2 | no | no |
| prospective_exps10_11_ge | TVD | ATI_cal_tvd | RHO_ols_tvd | 0.0174 | 0.0143 | 0.0031 | -0.0208 | 0.0270 | 0.8750 | 1.2163 | 2 | no | no |
| prospective_exps10_11_ge | TVD | ATI_cal_tvd | ICC_ols_tvd | 0.0174 | 0.0085 | 0.0089 | -0.0045 | 0.0239 | 0.5000 | 2.0443 | 2 | no | no |
| prospective_exps10_11_gt | RPS | ATI_cal_rps | CONST_mean_rps | 0.0168 | 0.0197 | -0.0029 | -0.0129 | 0.0081 | 0.6250 | 0.8518 | 3 | no | no |
| prospective_exps10_11_gt | RPS | ATI_cal_rps | CONST_median_q_rps | 0.0168 | 0.0147 | 0.0020 | -0.0135 | 0.0118 | 0.8750 | 1.1374 | 1 | no | no |
| prospective_exps10_11_gt | RPS | ATI_cal_rps | RHO_ols_rps | 0.0168 | 0.0074 | 0.0094 | 0.0020 | 0.0192 | 0.1250 | 2.2678 | 0 | no | no |
| prospective_exps10_11_gt | RPS | ATI_cal_rps | ICC_ols_rps | 0.0168 | 0.0022 | 0.0146 | 0.0075 | 0.0217 | 0.1250 | 7.7457 | 0 | no | no |
| prospective_exps10_11_gt | CE | ATI_cal_ce | CONST_mean_ce | 0.1032 | 0.1077 | -0.0044 | -0.0766 | 0.0677 | 1.0000 | 0.9587 | 2 | no | no |
| prospective_exps10_11_gt | CE | ATI_cal_ce | CONST_median_q_ce | 0.1032 | 0.0852 | 0.0180 | -0.0477 | 0.0624 | 0.6250 | 1.2116 | 1 | no | no |
| prospective_exps10_11_gt | CE | ATI_cal_ce | RHO_ols_ce | 0.1032 | 0.0434 | 0.0598 | 0.0141 | 0.1055 | 0.2500 | 2.3766 | 1 | no | no |
| prospective_exps10_11_gt | CE | ATI_cal_ce | ICC_ols_ce | 0.1032 | 0.0150 | 0.0882 | 0.0376 | 0.1388 | 0.1250 | 6.8750 | 0 | no | no |
| prospective_exps10_11_gt | TVD | ATI_cal_tvd | CONST_mean_tvd | 0.0446 | 0.0368 | 0.0078 | -0.0223 | 0.0381 | 0.6250 | 1.2127 | 1 | no | no |
| prospective_exps10_11_gt | TVD | ATI_cal_tvd | CONST_median_q_tvd | 0.0446 | 0.0338 | 0.0109 | -0.0143 | 0.0319 | 0.3750 | 1.3224 | 1 | no | no |
| prospective_exps10_11_gt | TVD | ATI_cal_tvd | RHO_ols_tvd | 0.0446 | 0.0143 | 0.0303 | 0.0088 | 0.0476 | 0.2500 | 3.1164 | 1 | no | no |
| prospective_exps10_11_gt | TVD | ATI_cal_tvd | ICC_ols_tvd | 0.0446 | 0.0085 | 0.0361 | 0.0218 | 0.0505 | 0.1250 | 5.2383 | 0 | no | no |
| exp07_lomfo_cv_infold_refit | RPS | ATI_cal_rps | CONST_mean_rps | 0.0087 | 0.0187 | -0.0100 | -0.0120 | -0.0077 | NA | 0.4661 | 47 | yes | NA |
| exp07_lomfo_cv_infold_refit | RPS | ATI_cal_rps | CONST_median_q_rps | 0.0087 | 0.0225 | -0.0138 | -0.0162 | -0.0116 | NA | 0.3881 | 35 | yes | NA |
| exp07_lomfo_cv_infold_refit | RPS | ATI_cal_rps | RHO_ols_rps | 0.0087 | 0.0092 | -0.0005 | -0.0013 | 0.0007 | NA | 0.9457 | 30 | no | NA |
| exp07_lomfo_cv_infold_refit | RPS | ATI_cal_rps | ICC_ols_rps | 0.0087 | 0.0036 | 0.0052 | 0.0042 | 0.0065 | NA | 2.4395 | 14 | no | NA |
| exp07_lomfo_cv_infold_refit | CE | ATI_cal_ce | CONST_mean_ce | 0.0515 | 0.1057 | -0.0542 | -0.0636 | -0.0429 | NA | 0.4875 | 47 | yes | NA |
| exp07_lomfo_cv_infold_refit | CE | ATI_cal_ce | CONST_median_q_ce | 0.0515 | 0.1283 | -0.0768 | -0.0896 | -0.0645 | NA | 0.4015 | 38 | yes | NA |
| exp07_lomfo_cv_infold_refit | CE | ATI_cal_ce | RHO_ols_ce | 0.0515 | 0.0535 | -0.0020 | -0.0059 | 0.0041 | NA | 0.9624 | 28 | no | NA |
| exp07_lomfo_cv_infold_refit | CE | ATI_cal_ce | ICC_ols_ce | 0.0515 | 0.0229 | 0.0286 | 0.0233 | 0.0363 | NA | 2.2489 | 15 | no | NA |
| exp07_lomfo_cv_infold_refit | TVD | ATI_cal_tvd | CONST_mean_tvd | 0.0196 | 0.0409 | -0.0213 | -0.0277 | -0.0150 | NA | 0.4793 | 47 | yes | NA |
| exp07_lomfo_cv_infold_refit | TVD | ATI_cal_tvd | CONST_median_q_tvd | 0.0196 | 0.0488 | -0.0292 | -0.0349 | -0.0250 | NA | 0.4020 | 34 | yes | NA |
| exp07_lomfo_cv_infold_refit | TVD | ATI_cal_tvd | RHO_ols_tvd | 0.0196 | 0.0197 | -0.0001 | -0.0033 | 0.0028 | NA | 0.9967 | 28 | no | NA |
| exp07_lomfo_cv_infold_refit | TVD | ATI_cal_tvd | ICC_ols_tvd | 0.0196 | 0.0075 | 0.0121 | 0.0097 | 0.0145 | NA | 2.6124 | 14 | no | NA |

## LORO

| src | unit | model | den | RPS | LORO RPS | dRPS | lo | hi | p | CE | dCE | lo | hi | p | TVD | Spearman | Pearson | ICC |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| exp07 | qwen36|H2 | alibaba/qwen3.6-27b-thinking | 45/45 | 0.1275 | 0.1469 | -0.0194 | -0.0274 | -0.0111 | 0.0010 | 1.4944 | -0.1723 | -0.2706 | -0.0750 | 0.0045 | 0.3969 | 0.8046 | 0.8519 | 0.8339 |
| exp07 | qwen36|R4 | alibaba/qwen3.6-27b-thinking | 45/45 | 0.1288 | 0.1469 | -0.0181 | -0.0287 | -0.0084 | 0.0025 | 1.5062 | -0.1606 | -0.2651 | -0.0575 | 0.0120 | 0.4035 | 0.8285 | 0.8638 | 0.8649 |
| exp07 | t2_sonnet5|H2 | anthropic/claude-sonnet-5-medium | 45/45 | 0.1288 | 0.1469 | -0.0181 | -0.0273 | -0.0089 | 0.0025 | 1.5031 | -0.1636 | -0.2603 | -0.0669 | 0.0065 | 0.4020 | 0.8499 | 0.8532 | 0.8279 |
| exp07 | gem31h|H2 | google/gemini-3.1-pro-preview-high | 45/45 | 0.1296 | 0.1469 | -0.0173 | -0.0291 | -0.0049 | 0.0185 | 1.5036 | -0.1631 | -0.2791 | -0.0488 | 0.0170 | 0.4047 | 0.9040 | 0.8736 | 0.8403 |
| exp07 | sol6h|H2 | openai/gpt-6-sol-high | 45/45 | 0.1296 | 0.1469 | -0.0173 | -0.0274 | -0.0077 | 0.0035 | 1.4998 | -0.1669 | -0.2766 | -0.0600 | 0.0095 | 0.4061 | 0.8294 | 0.8685 | 0.8414 |
| exp07 | opus55x|H2 | anthropic/claude-opus-5-5-no-fallback | 45/45 | 0.1297 | 0.1469 | -0.0172 | -0.0277 | -0.0068 | 0.0050 | 1.5022 | -0.1645 | -0.2677 | -0.0635 | 0.0080 | 0.4006 | 0.8483 | 0.8419 | 0.8341 |
| exp07 | gem31h|H1 | google/gemini-3.1-pro-preview-high | 45/45 | 0.1299 | 0.1469 | -0.0170 | -0.0277 | -0.0059 | 0.0080 | 1.5027 | -0.1640 | -0.2747 | -0.0565 | 0.0105 | 0.4029 | 0.8686 | 0.8679 | 0.8371 |
| exp07 | t2_qwen|H2 | alibaba/qwen3.6-27b-thinking | 45/45 | 0.1299 | 0.1469 | -0.0170 | -0.0257 | -0.0077 | 0.0045 | 1.5092 | -0.1575 | -0.2620 | -0.0549 | 0.0110 | 0.4116 | 0.8455 | 0.8554 | 0.8069 |
| exp07 | qwen36|H0 | alibaba/qwen3.6-27b-thinking | 45/45 | 0.1300 | 0.1469 | -0.0169 | -0.0298 | -0.0046 | 0.0165 | 1.5142 | -0.1525 | -0.2694 | -0.0408 | 0.0165 | 0.4015 | 0.8060 | 0.8420 | 0.8348 |
| exp07 | gem31h|R4 | google/gemini-3.1-pro-preview-high | 45/45 | 0.1301 | 0.1469 | -0.0168 | -0.0290 | -0.0041 | 0.0160 | 1.5082 | -0.1585 | -0.2738 | -0.0358 | 0.0220 | 0.4013 | 0.8062 | 0.8742 | 0.8463 |
| exp07 | t2_qwen|D0 | alibaba/qwen3.6-27b-thinking | 42/45 | 0.1309 | 0.1525 | -0.0216 | -0.0343 | -0.0075 | 0.0090 | 1.5075 | -0.1973 | -0.3285 | -0.0602 | 0.0135 | 0.3877 | 0.8218 | 0.8568 | 0.8426 |
| exp07 | sonnet5m|H2 | anthropic/claude-sonnet-5-medium | 45/45 | 0.1319 | 0.1469 | -0.0150 | -0.0273 | -0.0022 | 0.0370 | 1.5252 | -0.1415 | -0.2421 | -0.0411 | 0.0125 | 0.4010 | 0.7880 | 0.8024 | 0.8036 |
| exp07 | qwen36|H1 | alibaba/qwen3.6-27b-thinking | 45/45 | 0.1320 | 0.1469 | -0.0149 | -0.0257 | -0.0044 | 0.0145 | 1.5196 | -0.1471 | -0.2320 | -0.0630 | 0.0035 | 0.4116 | 0.8373 | 0.8259 | 0.8163 |
| exp07 | sonnet5m|D0 | anthropic/claude-sonnet-5-medium | 42/45 | 0.1322 | 0.1525 | -0.0203 | -0.0362 | -0.0019 | 0.0465 | 1.5176 | -0.1872 | -0.3195 | -0.0496 | 0.0210 | 0.3946 | 0.8183 | 0.8418 | 0.8269 |
| exp07 | sol6h|H1 | openai/gpt-6-sol-high | 45/45 | 0.1322 | 0.1469 | -0.0147 | -0.0251 | -0.0032 | 0.0285 | 1.5207 | -0.1460 | -0.2666 | -0.0288 | 0.0325 | 0.4174 | 0.8232 | 0.8677 | 0.7958 |
| exp07 | t2_luna|H2 | openai/gpt-6-luna-high | 45/45 | 0.1333 | 0.1469 | -0.0136 | -0.0248 | 0.0008 | 0.0735 | 1.5245 | -0.1422 | -0.2450 | -0.0407 | 0.0180 | 0.4061 | 0.8398 | 0.8187 | 0.7906 |
| exp07 | luna6h|H2 | openai/gpt-6-luna-high | 45/45 | 0.1337 | 0.1469 | -0.0132 | -0.0237 | 0.0000 | 0.0630 | 1.5259 | -0.1408 | -0.2365 | -0.0489 | 0.0145 | 0.4127 | 0.8467 | 0.8279 | 0.7898 |
| exp07 | luna6h|H0 | openai/gpt-6-luna-high | 45/45 | 0.1352 | 0.1469 | -0.0117 | -0.0234 | 0.0001 | 0.0815 | 1.5337 | -0.1330 | -0.2389 | -0.0296 | 0.0255 | 0.4151 | 0.7279 | 0.8183 | 0.7892 |
| exp07 | sonnet5m|R4 | anthropic/claude-sonnet-5-medium | 45/45 | 0.1355 | 0.1469 | -0.0114 | -0.0223 | -0.0013 | 0.0470 | 1.5467 | -0.1200 | -0.2403 | 0.0033 | 0.0760 | 0.4250 | 0.7499 | 0.7805 | 0.7511 |
| exp07 | sonnet5m|H1 | anthropic/claude-sonnet-5-medium | 45/45 | 0.1357 | 0.1469 | -0.0112 | -0.0191 | -0.0031 | 0.0165 | 1.5569 | -0.1098 | -0.2071 | -0.0088 | 0.0440 | 0.4211 | 0.7783 | 0.7912 | 0.7758 |
| exp07 | t2_sonnet5|D0 | anthropic/claude-sonnet-5-medium | 42/45 | 0.1360 | 0.1525 | -0.0165 | -0.0312 | 0.0014 | 0.0720 | 1.5376 | -0.1673 | -0.2985 | -0.0302 | 0.0290 | 0.4124 | 0.7940 | 0.8287 | 0.7925 |
| exp07 | luna6h|H1 | openai/gpt-6-luna-high | 45/45 | 0.1372 | 0.1469 | -0.0097 | -0.0229 | 0.0091 | 0.2959 | 1.5493 | -0.1175 | -0.2295 | -0.0035 | 0.0630 | 0.4201 | 0.8165 | 0.7937 | 0.7695 |
| exp07 | gem31h|H0 | google/gemini-3.1-pro-preview-high | 45/45 | 0.1388 | 0.1469 | -0.0081 | -0.0201 | 0.0033 | 0.2019 | 1.5608 | -0.1059 | -0.2052 | -0.0036 | 0.0595 | 0.4305 | 0.7125 | 0.8063 | 0.7607 |
| exp07 | luna6h|R4 | openai/gpt-6-luna-high | 45/45 | 0.1462 | 0.1469 | -0.0007 | -0.0112 | 0.0117 | 0.9250 | 1.6040 | -0.0627 | -0.1785 | 0.0517 | 0.3188 | 0.4512 | 0.6831 | 0.7648 | 0.5728 |
| exp10 | astra_codex | gpt-6-astra | 45/45 held-out items; 603/603 judgments | 0.1334 | 0.1469 | -0.0135 | -0.0244 | -0.0025 | 0.0350 | 1.5308 | -0.1359 | -0.2495 | -0.0269 | 0.0315 | 0.4231 | 0.8392 | 0.8218 | 0.7855 |
| exp10 | opus55_claude | claude-opus-5-5 | 45/45 held-out items; 585/603 judgments | 0.1324 | 0.1469 | -0.0145 | -0.0233 | -0.0053 | 0.0070 | 1.5214 | -0.1454 | -0.2635 | -0.0235 | 0.0300 | 0.4083 | 0.8058 | 0.8344 | 0.8119 |
| exp11 | qwen36_27b | Qwen/Qwen3.6-27B | 45/45 held-out items; 603/603 judgments | 0.1459 | 0.1469 | -0.0010 | -0.0160 | 0.0155 | 0.9070 | 1.6088 | -0.0579 | -0.1960 | 0.0790 | 0.4473 | 0.4471 | 0.6776 | 0.6837 | 0.6294 |
| exp11 | qwen3_coder_30b | Qwen/Qwen3-Coder-30B-A3B-Instruct | 45/45 held-out items; 603/603 judgments | 0.1788 | 0.1469 | 0.0319 | -0.0020 | 0.0811 | 0.1559 | 1.7822 | 0.1154 | -0.0965 | 0.3873 | 0.4468 | 0.5057 | -0.2256 | -0.3003 | -0.0819 |
| exp10 | grok47_cli | grok-4.7 | 30/45 held-out items; 135/603 judgments | 0.1304 | 0.1432 | -0.0128 | -0.0241 | -0.0010 | 0.0470 | 1.5091 | -0.0990 | -0.2011 | 0.0002 | 0.0655 | 0.4232 | 0.8526 | 0.8198 | 0.8186 |
| exp11 | phi4_14b | microsoft/phi-4 | 0/45 held-out items; 20/603 judgments | NA | NA | NA | NA | NA | NA | NA | NA | NA | NA | NA | NA | NA | NA | NA |

## ATI9

| model | def | min6 | lo | hi | min9 | lo | hi | argmin | eq6 | eq9 | lo | hi |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gpt-6-astra | ge | 0.3684 | 0.1794 | 0.5527 | 0.3684 | 0.1794 | 0.5527 | V_weak | 0.7935 | 0.8426 | 0.8005 | 0.8853 |
| gpt-6-astra | gt | 0.4595 | 0.2941 | 0.6305 | 0.4595 | 0.2941 | 0.6305 | V_overc | 0.8988 | 0.9128 | 0.8851 | 0.9385 |
| claude-opus-5-5 | ge | 0.8000 | 0.6875 | 0.8637 | 0.7556 | 0.5926 | 0.8361 | V_ord | 0.9271 | 0.9020 | 0.8662 | 0.9370 |
| claude-opus-5-5 | gt | 0.8000 | 0.6875 | 0.8974 | 0.7556 | 0.5926 | 0.8542 | V_ord | 0.9574 | 0.9222 | 0.8881 | 0.9534 |
| Qwen/Qwen3.6-27B | ge | 0.6216 | 0.4375 | 0.7778 | 0.6000 | 0.4048 | 0.6924 | V_ord | 0.8982 | 0.8704 | 0.8303 | 0.9072 |
| Qwen/Qwen3.6-27B | gt | 0.6216 | 0.4375 | 0.7895 | 0.6000 | 0.4048 | 0.6924 | V_ord | 0.9304 | 0.8918 | 0.8584 | 0.9230 |
| Qwen/Qwen3-Coder-30B-A3B-Instruct | ge | 0.2368 | 0.1304 | 0.3333 | 0.2368 | 0.1304 | 0.3333 | V_ms | 0.5932 | 0.6560 | 0.6108 | 0.7051 |
| Qwen/Qwen3-Coder-30B-A3B-Instruct | gt | 0.2368 | 0.1333 | 0.3539 | 0.2368 | 0.1333 | 0.3539 | V_ms | 0.7131 | 0.7360 | 0.6965 | 0.7806 |

## LOO

| subset | def | n | ATI | CONST_mean | CONST_med_q | RHO | ICC | r_mean | w_mean | r_med | w_med |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all_4 | ge | 4 | 0.0200 | 0.0197 | 0.0147 | 0.0074 | 0.0022 | 1.0195 | 2 | 1.3613 | 1 |
| drop_study_exp10 | ge | 2 | 0.0334 | 0.0164 | 0.0279 | 0.0080 | 0.0018 | 2.0342 | 0 | 1.1989 | 0 |
| drop_study_exp11 | ge | 2 | 0.0067 | 0.0229 | 0.0016 | 0.0067 | 0.0025 | 0.2910 | 2 | 4.2536 | 1 |
| drop_lab_OpenAI | ge | 3 | 0.0227 | 0.0188 | 0.0193 | 0.0080 | 0.0020 | 1.2118 | 1 | 1.1788 | 1 |
| drop_lab_Anthropic | ge | 3 | 0.0263 | 0.0184 | 0.0190 | 0.0072 | 0.0021 | 1.4273 | 1 | 1.3877 | 0 |
| drop_lab_Alibaba_Qwen | ge | 2 | 0.0067 | 0.0229 | 0.0016 | 0.0067 | 0.0025 | 0.2910 | 2 | 4.2536 | 1 |
| all_4 | gt | 4 | 0.0168 | 0.0197 | 0.0147 | 0.0074 | 0.0022 | 0.8518 | 3 | 1.1374 | 1 |
| drop_study_exp10 | gt | 2 | 0.0235 | 0.0164 | 0.0279 | 0.0080 | 0.0018 | 1.4290 | 1 | 0.8422 | 1 |
| drop_study_exp11 | gt | 2 | 0.0100 | 0.0229 | 0.0016 | 0.0067 | 0.0025 | 0.4374 | 2 | 6.3938 | 0 |
| drop_lab_OpenAI | gt | 3 | 0.0184 | 0.0188 | 0.0193 | 0.0080 | 0.0020 | 0.9803 | 2 | 0.9536 | 1 |
| drop_lab_Anthropic | gt | 3 | 0.0196 | 0.0184 | 0.0190 | 0.0072 | 0.0021 | 1.0643 | 2 | 1.0348 | 1 |
| drop_lab_Alibaba_Qwen | gt | 2 | 0.0100 | 0.0229 | 0.0016 | 0.0067 | 0.0025 | 0.4374 | 2 | 6.3938 | 0 |

## LOMFO folds

| heldout_family | n_heldout | n_train | n_q_train | lambda_rps_refit | lambda_rps_exp07_reference | spearman_ATI_cal_rps_refit | spearman_ATI_cal_rps_exp07_reference | CONST_mean_rps | CONST_median_q_rps | RHO_ols_rps_slope | ICC_ols_rps_slope |
|---|---|---|---|---|---|---|---|---|---|---|---|
| alibaba/qwen3.6-27b-thinking | 11 | 45 | 21 | 0.0100 | 0.0100 | 0.7727 | 0.7727 | 0.1551 | 0.1337 | -0.0393 | -0.0515 |
| anthropic/claude-opus-5-5-no-fallback | 5 | 51 | 28 | 0.0100 | 0.0100 | 0.7000 | 0.7000 | 0.1531 | 0.1328 | -0.0416 | -0.0529 |
| anthropic/claude-sonnet-5-medium | 11 | 45 | 22 | 0.1000 | 0.1000 | 0.8636 | 0.8636 | 0.1544 | 0.1321 | -0.0385 | -0.0527 |
| google/gemini-3.1-pro-preview-high | 9 | 47 | 25 | 0.0100 | 0.0100 | 0.7833 | 0.7833 | 0.1540 | 0.1333 | -0.0409 | -0.0528 |
| openai/gpt-6-luna-high | 11 | 45 | 24 | 0.0100 | 0.0100 | 0.8747 | 0.8747 | 0.1534 | 0.1319 | -0.0439 | -0.0535 |
| openai/gpt-6-sol-high | 9 | 47 | 25 | 0.0100 | 0.0100 | 0.7000 | 0.7000 | 0.1519 | 0.1322 | -0.0441 | -0.0527 |
