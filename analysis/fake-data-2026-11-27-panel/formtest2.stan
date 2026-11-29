// Joint model for the form-sensitivity test, second version (draft, fake data only; not a
// logged arm). Replaces formtest.stan, whose form term covered only context pairs read as
// "opposites" and which treated a rewrite's reading as independent of its original's.
//
// States s: 1 = no opposition, 2 = opposition set up in context, 3 = conventional antonyms,
// with pooled.stan's regression on balance. Humans report from s, as in panel.stan. The models
// report from one shared machine reading m in {1, 2, 3}, as in panel.stan, with
//   at x = 0 on an original, P(m | s) = softmax(base_s),
//   base_1 = (0, t1, t2), base_2 = (t3, 0, t4), base_3 = (t5, t6, 0);
// balance and rewriting then shift two sequential logits (Astra's review, 2026-11-27, finding 3):
//   any opposition (m != 1):          log[(P2 + P3) / P1] + kapo * x + vo
//   "opposites" given an opposition:  log[P3 / P2]        + kap * x  + vc
// so in every state:
//   kap   the log-odds of reading "opposites" rather than "only in context" per SD of balance;
//   kapo  the log-odds of reading any opposition rather than none, per SD;
//   vo, vc (rewrites only) the effect of rewriting itself, whatever it does to balance. The
//         control rewrites, which leave balance unchanged, are what separate them from kap.
// With every flag off and J = 0 this is panel.stan with kap_free = 0.
//
// A rewrite keeps its original's state s. Its reading is coupled to its original's through two
// 2x2 Plackett tables, one on the opposition reading (odds ratio exp(lor_o)) and one on
// "opposites" given opposition in both (exp(lor_c)). Both versions keep their marginal
// P(m | s, x). lor = 0 is independence.
//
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
  // log P(m | s) for a reading with base logits b, shifted by so (on any opposition) and sc (on
  // "opposites" given opposition). With so = sc = 0 it equals log_softmax(b).
  vector reading_lp(vector b, real so, real sc) {
    real opp = log_sum_exp(b[2], b[3]) - b[1] + so;
    real conv = b[3] - b[2] + sc;
    return segment(report_table(opp, conv), 2, 3);
  }
  // P(both) for two binary events with marginals p1, p2 and odds ratio psi (Plackett), written
  // without the subtraction that loses precision when P(both) is small. psi = 1 gives p1 * p2.
  real plackett11(real p1, real p2, real psi) {
    real S = 1 + (psi - 1) * (p1 + p2);
    real D = fmax(square(S) - 4 * psi * (psi - 1) * p1 * p2, 0);
    return 2 * psi * p1 * p2 / (S + sqrt(D));
  }
  // log P(an original's and its rewrite's model reports | s). lTo, lTr: log P(m | s) for each
  // version; lmo, lmr: log P(that version's reports | m).
  real pair_lp(vector lTo, vector lTr, vector lmo, vector lmr, real psi_o, real psi_c) {
    real e = 1e-15;
    real Ao = -expm1(lTo[1]);
    real Ar = -expm1(lTr[1]);
    real lPo = lTo[3] - log_sum_exp(lTo[2], lTo[3]);
    real lPr = lTr[3] - log_sum_exp(lTr[2], lTr[3]);
    real lQo = lTo[2] - log_sum_exp(lTo[2], lTo[3]);
    real lQr = lTr[2] - log_sum_exp(lTr[2], lTr[3]);
    real Po = exp(lPo);
    real Pr = exp(lPr);
    real q11 = plackett11(Ao, Ar, psi_o);
    real c33 = plackett11(Po, Pr, psi_c);
    real l10 = log(fmax(Ao - q11, e));
    real l01 = log(fmax(Ar - q11, e));
    real l11 = log(q11);
    vector[9] v;
    v[1] = log(fmax(1 - Ao - Ar + q11, e)) + lmo[1] + lmr[1];
    v[2] = l01 + lQr + lmo[1] + lmr[2];
    v[3] = l01 + lPr + lmo[1] + lmr[3];
    v[4] = l10 + lQo + lmo[2] + lmr[1];
    v[5] = l10 + lPo + lmo[3] + lmr[1];
    v[6] = l11 + log(fmax(1 - Po - Pr + c33, e)) + lmo[2] + lmr[2];
    v[7] = l11 + log(fmax(Pr - c33, e)) + lmo[2] + lmr[3];
    v[8] = l11 + log(fmax(Po - c33, e)) + lmo[3] + lmr[2];
    v[9] = l11 + log(c33) + lmo[3] + lmr[3];
    return log_sum_exp(v);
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
  int<lower=0> J;                          // rewrites, at most one per original
  array[N] int<lower=0, upper=J> rw;       // the rewrite of pair i, 0 if none
  vector[J] xr;                            // the rewrite's balance
  array[J, CM] int<lower=0, upper=4> RMr;
  real<lower=0> prior_b_sd;
  real<lower=0> prior_acc_sd;
  vector[4] mu_acc;
  real mu_t;
  real<lower=0> sd_t;
  int<lower=0, upper=1> form_free;
  int<lower=0, upper=1> ver_free;
  int<lower=0, upper=1> dep;
  real<lower=0> kap_sd;
  real<lower=0> lor_sd;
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
  array[form_free] real kap;
  array[form_free] real kapo;
  array[ver_free] real vc;
  array[ver_free] real vo;
  array[dep] real<lower=0> lor_o;
  array[dep] real<lower=0> lor_c;
}
model {
  vector[N] eta0 = a0 + b0 * x + F * d0;
  vector[N] eta1 = a1 + beta * x + F * gam + tau * zg[g];
  real k = form_free ? kap[1] : 0;
  real ko = form_free ? kapo[1] : 0;
  real vo_ = ver_free ? vo[1] : 0;
  real vc_ = ver_free ? vc[1] : 0;
  real psi_o = dep ? exp(lor_o[1]) : 1;
  real psi_c = dep ? exp(lor_c[1]) : 1;
  array[3] vector[3] base;
  array[CH, 3] vector[5] th;
  array[CM, 3] vector[5] tm;
  base[1] = [0, t[1], t[2]]';
  base[2] = [t[3], 0, t[4]]';
  base[3] = [t[5], t[6], 0]';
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
  kapo ~ normal(0, kap_sd);
  vc ~ normal(0, 1);
  vo ~ normal(0, 1);
  lor_o ~ normal(0, lor_sd);
  lor_c ~ normal(0, lor_sd);
  for (c in 1:CH) for (s in 1:3)
    th[c, s] = report_table(s == 1 ? fa[c] : fa[c] + dsens[c], s == 3 ? fc[c] + dconv[c] : fc[c]);
  for (c in 1:CM) for (m in 1:3)
    tm[c, m] = report_table(m == 1 ? mfa[c] : mfa[c] + mdsens[c], m == 3 ? mfc[c] + mdconv[c] : mfc[c]);
  for (i in 1:N) {
    real lo = log_inv_logit(eta0[i]);
    vector[3] lp = [log1m_inv_logit(eta0[i]), lo + log1m_inv_logit(eta1[i]), lo + log_inv_logit(eta1[i])]';
    vector[3] lm = rep_vector(0, 3);
    for (s in 1:3) for (c in 1:CH) lp[s] += th[c, s][RH[i, c] + 1];
    for (m in 1:3) for (c in 1:CM) lm[m] += tm[c, m][RM[i, c] + 1];
    if (rw[i] == 0) {
      for (s in 1:3) lp[s] += log_sum_exp(reading_lp(base[s], ko * x[i], k * x[i]) + lm);
    } else {
      int j = rw[i];
      vector[3] lmr = rep_vector(0, 3);
      for (m in 1:3) for (c in 1:CM) lmr[m] += tm[c, m][RMr[j, c] + 1];
      for (s in 1:3)
        lp[s] += pair_lp(reading_lp(base[s], ko * x[i], k * x[i]),
                         reading_lp(base[s], ko * xr[j] + vo_, k * xr[j] + vc_), lm, lmr, psi_o, psi_c);
    }
    target += log_sum_exp(lp);
  }
}
generated quantities {
  matrix[3, 3] T;   // P(m | s) at x = 0, original version
  T[1] = softmax([0, t[1], t[2]]')';
  T[2] = softmax([t[3], 0, t[4]]')';
  T[3] = softmax([t[5], t[6], 0]')';
}
