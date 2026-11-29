// Coders plus Jev, with the form-sensitivity test's rewrites (draft, fake data only; not a
// logged arm). The extension is coded by Jev alone (DECISIONS 2026-11-27), so this is the model
// the extension's sizing rests on. Muse and Claude can contribute optional run counts.
//
// States s: 1 = no opposition, 2 = opposition set up in context, 3 = conventional antonyms,
// with pooled.stan's regression on balance, by relation group (beta_g):
//   beta_mode 0: one beta for every group (complete pooling; the registered estimand on the 200);
//   beta_mode 1: partial pooling, beta_g = beta + sbeta * z, sbeta ~ half-normal(0, sbeta_sd).
//     With two groups the data say little about sbeta, so sbeta_sd sets the pooling; the
//     sizing reports a range of it (README);
//   beta_mode 2: no pooling, each beta_g ~ normal(0, prior_b_sd).
// beta_mean, the mean of the two group effects, is reported in every mode.
// Humans report from s, as in pooled.stan; only the 200 have them.
//
// Jev gives probabilities. Each pair's observation for a question is the mean over Jev's
// wordings (question 1: three; question 4: two directions x two option orders, so the
// direction effect is the same for every pair) of the logit of its probability, clipped at
// 0.005 and 0.995. Given s:
//   original  j_q = m_q[s] + b_q[grp] * x + u_q + e_q
//   rewrite   j_q = m_q[s] + b_q[grp] * x + w_q[grp] * (xr - x) + v_q + u_q + e_q'
// u_q: Jev's pair effect, the same for both versions; e_q: noise. Given s, an original and its
// rewrite are bivariate normal with SD sd_q each and correlation rho_q (the pair effect's share
// of the variance), so u is integrated out exactly. Without rewrites rho_q has no data and stays
// at its prior; parameterising by sd and rho, not by the two SDs, keeps that from leaving a
// ridge for the sampler.
//   w_q[grp]  the within-pair form slope, per SD of balance, by relation group
//             (1 antithesis, 2 contrast, concession and the rest); the rewrites inform it;
//   b_q[grp]  the between-pair form slope, which is what biases the extension;
//   v_q       the effect of rewriting itself, which the controls separate from w.
// slope_mode 0: b = w (the transport assumption). 1: b free, prior normal(0, kap_sd): the check
// that the extension then adds little about beta. 2: b = w + delta, delta fixed as data.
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
  vector[N] x;
  int<lower=0> K;
  matrix[N, K] F;
  int<lower=1> G;
  array[N] int<lower=1, upper=G> g;
  array[N] int<lower=1, upper=2> grp;
  array[N, CH] int<lower=0, upper=4> RH;
  vector[N] j1;
  vector[N] j4;
  int<lower=0> J;
  array[N] int<lower=0, upper=J> rw;
  vector[J] xr;
  vector[J] r1;
  vector[J] r4;
  real<lower=0> prior_b_sd;
  real<lower=0> prior_acc_sd;
  vector[4] mu_acc;
  real<lower=0> kap_sd;
  int<lower=0, upper=2> slope_mode;
  int<lower=0, upper=2> beta_mode;
  real<lower=0> sbeta_sd;
  vector[2] delta1;                        // slope_mode 2: b1 - w1, by group
  vector[2] delta4;
  int<lower=0> M;                          // run-based raters
  int<lower=0, upper=N> RP;                // pairs with any run counts
  array[N] int<lower=0, upper=RP> run_pair;
  // By pair, model, version: valid, Q1 yes, Q1 unsure, Q4 reported, Q4 decisive, Q4 conventional.
  array[RP, M, 2, 6] int<lower=0> run_counts;
}
transformed data {
  vector[N] mean1 = j1;
  vector[N] mean4 = j4;
  vector[J] diff1;
  vector[J] diff4;
  vector[J] dx;
  array[J] int rewrite_grp;
  array[J] int rewrite_count = rep_array(0, J);
  array[RP] int run_pair_count = rep_array(0, RP);
  for (i in 1:N) {
    if (rw[i] > 0) {
      int j = rw[i];
      rewrite_count[j] += 1;
      mean1[i] = 0.5 * (j1[i] + r1[j]);
      mean4[i] = 0.5 * (j4[i] + r4[j]);
      diff1[j] = r1[j] - j1[i];
      diff4[j] = r4[j] - j4[i];
      dx[j] = xr[j] - x[i];
      rewrite_grp[j] = grp[i];
    }
    if (run_pair[i] > 0) {
      int p = run_pair[i];
      run_pair_count[p] += 1;
      for (m in 1:M) for (v in 1:2) {
        array[6] int c = run_counts[p, m, v];
        if (c[2] + c[3] > c[1] || c[4] > c[2] || c[5] > c[4] || c[6] > c[5])
          reject("Invalid nested run counts for pair ", i, ", model ", m, ", version ", v);
        if (v == 2 && rw[i] == 0 && c[1] > 0)
          reject("Rewrite run counts lack a matching rewrite for pair ", i);
      }
    }
  }
  if (M == 0 && RP > 0) reject("Run pairs supplied without a run-based rater");
  for (p in 1:RP) if (run_pair_count[p] != 1) reject("Run pair assigned ", run_pair_count[p], " times");
  for (j in 1:J) if (rewrite_count[j] != 1) reject("Rewrite assigned ", rewrite_count[j], " times");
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
  vector[3] m1;
  vector[3] m4;
  real<lower=0> sd1;
  real<lower=0, upper=1> rho1;
  real<lower=0> sd4;
  real<lower=0, upper=1> rho4;
  vector[2] w1;
  vector[2] w4;
  array[slope_mode == 1] vector[2] bf1;
  array[slope_mode == 1] vector[2] bf4;
  real v1;
  real v4;
  array[beta_mode == 1] real<lower=0> sbeta;
  array[beta_mode == 1] vector[2] zb;
  array[beta_mode == 2] vector[2] bsep;
  matrix[2, M] run_base;
  matrix<lower=0>[2, M] run_separation;
  matrix[2, M] run_unsure;
  matrix[2, M] run_version;
  array[2] matrix[2, M] run_b;              // Q1/Q4, group, rater
  array[2] matrix[2, M] run_w;
  matrix[RP, 2] run_shared_z;
  array[2] matrix[RP, M] run_item_z;
  vector<lower=0, upper=1>[2 * (RP > 0)] run_shared_fraction;
  matrix<lower=0>[2, M] run_sd;
}
transformed parameters {
  vector[2] beta_g = beta_mode == 0 ? rep_vector(beta, 2) : (beta_mode == 1 ? beta + sbeta[1] * zb[1] : bsep[1]);
  vector[2] b1 = slope_mode == 0 ? w1 : (slope_mode == 1 ? bf1[1] : w1 + delta1);
  vector[2] b4 = slope_mode == 0 ? w4 : (slope_mode == 1 ? bf4[1] : w4 + delta4);
}
model {
  vector[N] eta0 = a0 + b0 * x + F * d0;
  vector[N] eta1 = a1 + beta_g[grp] .* x + F * gam + tau * zg[g];
  vector[N] centered1 = mean1 - b1[grp] .* x;
  vector[N] centered4 = mean4 - b4[grp] .* x;
  vector[J] shift1 = w1[rewrite_grp] .* dx + v1;
  vector[J] shift4 = w4[rewrite_grp] .* dx + v4;
  vector[2 * (RP > 0)] shared_share = sqrt(run_shared_fraction);
  vector[2 * (RP > 0)] item_share = sqrt(1 - run_shared_fraction);
  array[CH, 3] vector[5] th;
  real mean_sd1 = sd1 * sqrt(0.5 * (1 + rho1));
  real mean_sd4 = sd4 * sqrt(0.5 * (1 + rho4));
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
  m1 ~ normal(0, 3);
  m4 ~ normal(0, 3);
  sd1 ~ normal(0, 3);
  sd4 ~ normal(0, 3);
  rho1 ~ beta(2, 2);
  rho4 ~ beta(2, 2);
  w1 ~ normal(0, kap_sd);
  w4 ~ normal(0, kap_sd);
  for (k in 1:(slope_mode == 1)) { bf1[k] ~ normal(0, kap_sd); bf4[k] ~ normal(0, kap_sd); }
  v1 ~ normal(0, 1);
  v4 ~ normal(0, 1);
  sbeta ~ normal(0, sbeta_sd);
  for (k in 1:(beta_mode == 1)) zb[k] ~ std_normal();
  for (k in 1:(beta_mode == 2)) bsep[k] ~ normal(0, prior_b_sd);
  run_base[1] ~ normal(0, 3);
  run_base[2] ~ student_t(4, -3, 4);
  to_vector(run_separation) ~ normal(2, 2);
  run_unsure[1] ~ normal(-3, 1.5);
  run_unsure[2] ~ normal(-3, 1.5);
  to_vector(run_version) ~ normal(0, 1);
  to_vector(run_shared_z) ~ std_normal();
  run_shared_fraction ~ beta(1, 1);
  to_vector(run_sd) ~ student_t(4, 0, 5);
  for (q in 1:2) {
    to_vector(run_b[q]) ~ normal(0, kap_sd);
    to_vector(run_w[q]) ~ normal(0, kap_sd);
    to_vector(run_item_z[q]) ~ std_normal();
  }
  for (c in 1:CH) for (s in 1:3)
    th[c, s] = report_table(s == 1 ? fa[c] : fa[c] + dsens[c], s == 3 ? fc[c] + dconv[c] : fc[c]);
  // The mean and difference of the two Gaussian reports are independent.
  // Only the mean depends on the latent state. The transform has unit Jacobian.
  if (J > 0) {
    diff1 ~ normal(shift1, sd1 * sqrt(2 * (1 - rho1)));
    diff4 ~ normal(shift4, sd4 * sqrt(2 * (1 - rho4)));
  }
  for (i in 1:N) {
    real lo = log_inv_logit(eta0[i]);
    vector[3] lp = [log1m_inv_logit(eta0[i]), lo + log1m_inv_logit(eta1[i]), lo + log_inv_logit(eta1[i])]';
    real y1 = centered1[i];
    real y4 = centered4[i];
    real sigma1 = sd1;
    real sigma4 = sd4;
    if (rw[i] > 0) {
      y1 -= 0.5 * shift1[rw[i]];
      y4 -= 0.5 * shift4[rw[i]];
      sigma1 = mean_sd1;
      sigma4 = mean_sd4;
    }
    for (s in 1:3) for (c in 1:CH) lp[s] += th[c, s][RH[i, c] + 1];
    for (s in 1:3)
      lp[s] += normal_lpdf(y1 | m1[s], sigma1) + normal_lpdf(y4 | m4[s], sigma4);
    if (run_pair[i] > 0) {
      int p = run_pair[i];
      for (m in 1:M) {
        vector[2] base;
        for (q in 1:2)
          base[q] = run_base[q, m] + run_b[q][grp[i], m] * x[i] +
                    run_sd[q, m] * (run_shared_z[p, q] * shared_share[q] + run_item_z[q][p, m] * item_share[q]);
        for (v in 1:2) {
          array[6] int c = run_counts[p, m, v];
          vector[2] eta = base;
          if (c[1] == 0) continue;
          if (v == 2)
            for (q in 1:2) eta[q] += run_version[q, m] + run_w[q][grp[i], m] * dx[rw[i]];
          // Q1 unsure among the non-yes reports. Q4 unsure among the nonempty Q4 reports.
          target += binomial_logit_lpmf(c[3] | c[1] - c[2], run_unsure[1, m]);
          target += binomial_logit_lpmf(c[4] - c[5] | c[4], run_unsure[2, m]);
          for (s in 1:3) {
            lp[s] += binomial_logit_lpmf(c[2] | c[1], eta[1] + (s > 1) * run_separation[1, m]);
            lp[s] += binomial_logit_lpmf(c[6] | c[5], eta[2] + (s == 3) * run_separation[2, m]);
          }
        }
      }
    }
    target += log_sum_exp(lp);
  }
}
generated quantities {
  real beta_mean = mean(beta_g);
}
