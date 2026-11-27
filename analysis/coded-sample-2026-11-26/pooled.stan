// Pooled two-coder error model for the round-2 codes (DECISIONS 2026-10-22 item 4;
// 2026-11-22 point f; 2026-11-26 item 4). Each pair has a latent state
//   1 = no opposition, 2 = opposition set up in context, 3 = conventional antonyms,
// marginalized out. Balance enters on the whole-unit score only (x is the same for both
// coders; clause and phrase spans differ by coder).
//   P(opposition)               = inv_logit(a0 + b0 * x + F * d0)
//   P(conventional | opposition) = inv_logit(a1 + beta * x + F * gam + genre effect)
// Coder c reports an opposition with probability inv_logit(fa[c]) in state 1 and
// inv_logit(fa[c] + dsens[c]) in states 2 and 3 (dsens > 0: a coder is likelier to report
// an opposition when there is one). Given a reported opposition, the coder calls it
// conventional with probability inv_logit(fc[c]) in states 1 and 2 and inv_logit(fc[c] +
// dconv[c]) in state 3 (dconv > 0). Errors are independent between coders given the state.
// Reports: 0 not coded, 1 no opposition (no or unsure), 2 "only in context",
//          3 "opposites on their own", 4 opposition with Q4 unsure.
data {
  int<lower=1> N;
  int<lower=1> C;
  vector[N] x;
  int<lower=0> K;
  matrix[N, K] F;
  int<lower=1> G;
  array[N] int<lower=1, upper=G> g;
  array[N, C] int<lower=0, upper=4> R;
  real<lower=0> prior_b_sd;
  real<lower=0> prior_acc_sd;   // SD of the four accuracy priors: 1, or 2 in the sensitivity arm
  vector[C] mu_fa;              // accuracy prior centres, per coder (coded_fit.R, CF_PRIOR_MU)
  vector[C] mu_dsens;
  vector[C] mu_fc;
  vector[C] mu_dconv;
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
  vector[C] fa;
  vector<lower=0>[C] dsens;
  vector[C] fc;
  vector<lower=0>[C] dconv;
}
model {
  vector[N] eta0 = a0 + b0 * x + F * d0;
  vector[N] eta1 = a1 + beta * x + F * gam + tau * zg[g];
  a0 ~ student_t(3, 0, 2.5);
  a1 ~ student_t(3, 0, 2.5);
  b0 ~ normal(0, prior_b_sd);
  beta ~ normal(0, prior_b_sd);
  d0 ~ normal(0, prior_b_sd);
  gam ~ normal(0, prior_b_sd);
  tau ~ normal(0, 1);
  zg ~ std_normal();
  fa ~ normal(mu_fa, prior_acc_sd);       // P(report opposition | none); default centre -1.4, near 0.2
  dsens ~ normal(mu_dsens, prior_acc_sd); // P(report opposition | opposition); 2.5, near 0.75
  fc ~ normal(mu_fc, prior_acc_sd);       // P(call conventional | not conventional); -2, near 0.12
  dconv ~ normal(mu_dconv, prior_acc_sd); // P(call conventional | conventional); 3, near 0.73
  for (i in 1:N) {
    real lo = log_inv_logit(eta0[i]);
    real ln = log1m_inv_logit(eta0[i]);
    vector[3] lp = [ln, lo + log1m_inv_logit(eta1[i]), lo + log_inv_logit(eta1[i])]';
    for (c in 1:C) {
      int r = R[i, c];
      if (r == 0) continue;
      for (s in 1:3) {
        real po = s == 1 ? fa[c] : fa[c] + dsens[c];
        real pc = s == 3 ? fc[c] + dconv[c] : fc[c];
        if (r == 1) lp[s] += log1m_inv_logit(po);
        else if (r == 2) lp[s] += log_inv_logit(po) + log1m_inv_logit(pc);
        else if (r == 3) lp[s] += log_inv_logit(po) + log_inv_logit(pc);
        else lp[s] += log_inv_logit(po);
      }
    }
    target += log_sum_exp(lp);
  }
}
