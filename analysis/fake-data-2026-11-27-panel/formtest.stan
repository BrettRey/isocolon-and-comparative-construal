// Joint model for the form-sensitivity test (draft, fake data only; not a logged arm).
// Extends panel.stan in three ways:
//   - pairs may be coded by the models only (all human reports 0): extension pairs;
//   - a rewritten pair (same meaning, lower balance xr) shares its original's latent state s
//     and gets its own machine reading, with P(m | s) evaluated at its own balance;
//   - report likelihoods are looked up from per-rater tables, so large N stays affordable.
// States: 1 = no opposition, 2 = opposition set up in context, 3 = conventional antonyms.
//   P(m | s = 1) = softmax(0, t[1], t[2])
//   P(m | s = 2) = softmax(t[3], 0, t[4] + kap * x)
//   P(m | s = 3) = softmax(t[5], t[6], 0)
// Reports: 0 not coded, 1 no opposition, 2 "only in context", 3 "opposites", 4 Q4 unsure.
functions {
  vector report_table(real po, real pc) {
    vector[5] v;
    v[1] = 0;
    v[2] = log1m_inv_logit(po);
    v[3] = log_inv_logit(po) + log1m_inv_logit(pc);
    v[4] = log_inv_logit(po) + log_inv_logit(pc);
    v[5] = log_inv_logit(po);
    return v;
  }
}
data {
  int<lower=1> N;
  int<lower=1> CH;
  int<lower=1> CM;
  vector[N] x;
  int<lower=0> K;
  matrix[N, K] F;
  int<lower=1> G;
  array[N] int<lower=1, upper=G> g;
  array[N, CH] int<lower=0, upper=4> RH;
  array[N, CM] int<lower=0, upper=4> RM;
  int<lower=0> J;                          // rewrites
  array[J] int<lower=1, upper=N> par;      // the original each rewrite belongs to
  vector[J] xr;                            // the rewrite's balance
  array[J, CM] int<lower=0, upper=4> RMr;
  real<lower=0> prior_b_sd;
  real<lower=0> prior_acc_sd;
  vector[4] mu_acc;
  real mu_t;
  real<lower=0> sd_t;
  real<lower=0> kap_sd;
}
parameters {
  real a0;
  real b0;
  vector[K] d0;
  real a1;
  real beta;
  vector[K] gam;
  real<lower=0> tau;
  vector[G] zg;
  vector[CH] fa;
  vector<lower=0>[CH] dsens;
  vector[CH] fc;
  vector<lower=0>[CH] dconv;
  vector[CM] mfa;
  vector<lower=0>[CM] mdsens;
  vector[CM] mfc;
  vector<lower=0>[CM] mdconv;
  vector[6] t;
  real kap;
}
model {
  vector[N] eta0 = a0 + b0 * x + F * d0;
  vector[N] eta1 = a1 + beta * x + F * gam + tau * zg[g];
  array[CH, 3] vector[5] th;
  array[CM, 3] vector[5] tm;
  vector[3] r1 = log_softmax([0, t[1], t[2]]');
  vector[3] r3 = log_softmax([t[5], t[6], 0]');
  matrix[N, 3] rw = rep_matrix(0, N, 3);
  a0 ~ student_t(3, 0, 2.5);
  a1 ~ student_t(3, 0, 2.5);
  b0 ~ normal(0, prior_b_sd);
  beta ~ normal(0, prior_b_sd);
  d0 ~ normal(0, prior_b_sd);
  gam ~ normal(0, prior_b_sd);
  tau ~ normal(0, 1);
  zg ~ std_normal();
  fa ~ normal(mu_acc[1], prior_acc_sd);
  dsens ~ normal(mu_acc[2], prior_acc_sd);
  fc ~ normal(mu_acc[3], prior_acc_sd);
  dconv ~ normal(mu_acc[4], prior_acc_sd);
  mfa ~ normal(mu_acc[1], prior_acc_sd);
  mdsens ~ normal(mu_acc[2], prior_acc_sd);
  mfc ~ normal(mu_acc[3], prior_acc_sd);
  mdconv ~ normal(mu_acc[4], prior_acc_sd);
  t ~ normal(mu_t, sd_t);
  kap ~ normal(0, kap_sd);
  for (c in 1:CH) for (s in 1:3)
    th[c, s] = report_table(s == 1 ? fa[c] : fa[c] + dsens[c], s == 3 ? fc[c] + dconv[c] : fc[c]);
  for (c in 1:CM) for (m in 1:3)
    tm[c, m] = report_table(m == 1 ? mfa[c] : mfa[c] + mdsens[c], m == 3 ? mfc[c] + mdconv[c] : mfc[c]);
  // rewrites: each adds, for its original's state s, log sum_m P(m | s, xr) P(reports | m)
  for (j in 1:J) {
    vector[3] lm = rep_vector(0, 3);
    vector[3] r2 = log_softmax([t[3], 0, t[4] + kap * xr[j]]');
    for (m in 1:3) for (c in 1:CM) lm[m] += tm[c, m][RMr[j, c] + 1];
    rw[par[j], 1] += log_sum_exp(r1 + lm);
    rw[par[j], 2] += log_sum_exp(r2 + lm);
    rw[par[j], 3] += log_sum_exp(r3 + lm);
  }
  for (i in 1:N) {
    real lo = log_inv_logit(eta0[i]);
    vector[3] lp = [log1m_inv_logit(eta0[i]), lo + log1m_inv_logit(eta1[i]), lo + log_inv_logit(eta1[i])]';
    vector[3] lm = rep_vector(0, 3);
    vector[3] r2 = log_softmax([t[3], 0, t[4] + kap * x[i]]');
    for (s in 1:3) for (c in 1:CH) lp[s] += th[c, s][RH[i, c] + 1];
    for (m in 1:3) for (c in 1:CM) lm[m] += tm[c, m][RM[i, c] + 1];
    lp[1] += log_sum_exp(r1 + lm);
    lp[2] += log_sum_exp(r2 + lm);
    lp[3] += log_sum_exp(r3 + lm);
    target += log_sum_exp(lp + rw[i]');
  }
}
