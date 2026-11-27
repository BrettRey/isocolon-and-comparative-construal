// Pooled error model with a shared machine reading (draft, fake data only; not a logged arm).
// Extends analysis/coded-sample-2026-11-26/pooled.stan. Each pair has a latent state s
//   1 = no opposition, 2 = opposition set up in context, 3 = conventional antonyms,
// with the same regression on balance as pooled.stan. Human raters report from s, with
// independent errors given s, exactly as in pooled.stan.
// The model raters don't report from s. All of them report from one shared machine reading
// m in {1, 2, 3}, with their own errors given m (same parameterisation, same ordering
// constraints). The models can then agree with each other because they read alike, and
// that agreement says about s only what the reading matrix T = P(m | s) allows. T is
// estimated, and only the human raters link it to s.
//   P(m | s = 1) = softmax(0, t[1], t[2])
//   P(m | s = 2) = softmax(t[3], 0, t[4] + kap * x)   kap: the machine reading of "opposites"
//   P(m | s = 3) = softmax(t[5], t[6], 0)              rising with balance when it isn't (W3)
// With kap_free = 0, kap is fixed at 0.
// Reports: 0 not coded, 1 no opposition, 2 "only in context", 3 "opposites on their own",
//          4 opposition with Q4 unsure.
functions {
  real report_lp(int r, real po, real pc) {
    if (r == 1) return log1m_inv_logit(po);
    if (r == 2) return log_inv_logit(po) + log1m_inv_logit(pc);
    if (r == 3) return log_inv_logit(po) + log_inv_logit(pc);
    return log_inv_logit(po);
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
  real<lower=0> prior_b_sd;
  real<lower=0> prior_acc_sd;
  vector[4] mu_acc;            // fa, dsens, fc, dconv centres, the same for every rater (CF_PRIOR_MU)
  real mu_t;                   // centre of the off-diagonal reading logits
  real<lower=0> sd_t;
  int<lower=0, upper=1> kap_free;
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
  array[kap_free] real kap;
}
model {
  vector[N] eta0 = a0 + b0 * x + F * d0;
  vector[N] eta1 = a1 + beta * x + F * gam + tau * zg[g];
  real k = kap_free ? kap[1] : 0;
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
  if (kap_free) kap ~ normal(0, prior_b_sd);
  for (i in 1:N) {
    real lo = log_inv_logit(eta0[i]);
    real ln = log1m_inv_logit(eta0[i]);
    vector[3] lp = [ln, lo + log1m_inv_logit(eta1[i]), lo + log_inv_logit(eta1[i])]';
    vector[3] lm = rep_vector(0, 3);   // log P(model reports | m)
    for (s in 1:3) {
      for (c in 1:CH) {
        int r = RH[i, c];
        if (r == 0) continue;
        lp[s] += report_lp(r, s == 1 ? fa[c] : fa[c] + dsens[c], s == 3 ? fc[c] + dconv[c] : fc[c]);
      }
    }
    for (m in 1:3) {
      for (c in 1:CM) {
        int r = RM[i, c];
        if (r == 0) continue;
        lm[m] += report_lp(r, m == 1 ? mfa[c] : mfa[c] + mdsens[c], m == 3 ? mfc[c] + mdconv[c] : mfc[c]);
      }
    }
    {
      matrix[3, 3] lT;
      lT[1] = log_softmax([0, t[1], t[2]]')';
      lT[2] = log_softmax([t[3], 0, t[4] + k * x[i]]')';
      lT[3] = log_softmax([t[5], t[6], 0]')';
      for (s in 1:3) lp[s] += log_sum_exp(lT[s]' + lm);
    }
    target += log_sum_exp(lp);
  }
}
generated quantities {
  matrix[3, 3] T;   // P(m | s) at x = 0
  T[1] = softmax([0, t[1], t[2]]')';
  T[2] = softmax([t[3], 0, t[4]]')';
  T[3] = softmax([t[5], t[6], 0]')';
}
