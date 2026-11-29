# Fake data sizing the form-sensitivity test, second version (analysis/llm-coding-2026-11-27/
# FORM-TEST.md; Brett: "2 approve"). Draft; not a logged arm. Replaces sim_formtest.R, whose
# fit had a form term too narrow for the simulated effect (README, "first look").
#
# Question: with at most about 150 rewritten pairs (the pool's 158 antithesis pairs, less
# rewrites that fail the meaning or balance check), can the extension's tiers 1-2 (about 1,000
# pairs coded only by models) add precision about beta without faking it when the models react
# to form?
#
# Uses the real round-2 pairs and their whole-unit length+syntax balance (stage 2's
# cache/scored/pairs.tsv). No round-2 codes are read and nothing is joined.
#
# Each draw:
#   1. pairs: the real 200, plus M = max(EXT, FT) model-only pairs resampled from the 200's rows;
#   2. truth, coders A and B, the adjudicator H (on the 200 only): as in sim_panel.R;
#   3. three models, three runs each, on every pair, as in sim_panel.R (shared misreading lam 2,
#      per-model pair effect sd 0.7), plus a form effect in worlds W1-W3:
#        "opposites" logit + kc[k] * f(x), opposition logit + ko[k] * f(x);
#   4. FT rewrites on the first FT model-only pairs. Two thirds lower balance by U(0.5, 1.5) SD;
#      one third are controls, which leave it unchanged (+ N(0, 0.15)). Every rewrite keeps its
#      original's truth, shared misreading and per-model pair effects, gets new run noise, and
#      gets the effect of rewriting itself (REWRITE, unrelated to balance) as well as the form
#      effect at its own balance.
# Worlds: W0 no form effect; W1 the form effect the fit assumes (linear, the same for every
# model); W2 one that differs by model; W3 one that acts only above average balance.
# Fit: formtest2.stan with kap, kapo, the version terms and the coupling free, unless the cell
# says otherwise.
#
# Run from the project root:
#   Rscript analysis/fake-data-2026-11-27-panel/sim_formtest2.R bench          # no Stan
#   Rscript analysis/fake-data-2026-11-27-panel/sim_formtest2.R check
#   Rscript analysis/fake-data-2026-11-27-panel/sim_formtest2.R time
#   Rscript analysis/fake-data-2026-11-27-panel/sim_formtest2.R run STAGE

suppressPackageStartupMessages(library(parallel))
source("analysis/coded-sample-2026-11-26/coded_fit.R")
here <- "analysis/fake-data-2026-11-27-panel"
args <- commandArgs(trailingOnly = TRUE)
MODE <- if (length(args)) args[1] else "bench"
CORES <- 8
ST <- list(chains = 2, iter = 1000, adapt_delta = 0.95)
dir.create(file.path(here, "results"), showWarnings = FALSE)

P <- cf_prepare_pairs(read.delim("analysis/fake-data-2026-11-26/cache/scored/pairs.tsv", stringsAsFactors = FALSE))
N0 <- nrow(P)
Fm0 <- model.matrix(~ frame, P)[, -1, drop = FALSE]

HUM <- list(
  A = list(sensO = 0.85, specO = 0.82, sensL = 0.60, specL = 0.98, q4u = 0.04),
  B = list(sensO = 0.72, specO = 0.84, sensL = 0.85, specL = 0.88, q4u = 0))
ADJ <- list(sensO = 0.80, specO = 0.85, sensL = 0.75, specL = 0.93, q4u = 0.02)
MOD <- list(
  M1 = list(sensO = 0.88, specO = 0.85, sensL = 0.75, specL = 0.94),
  M2 = list(sensO = 0.85, specO = 0.88, sensL = 0.70, specL = 0.95),
  M3 = list(sensO = 0.90, specO = 0.80, sensL = 0.85, specL = 0.85))
RUNS <- 3; MODEL_SD <- 0.7; LAM <- 2
REWRITE <- c(dc = -0.3, do = -0.2)  # rewriting itself: on the "opposites" and opposition logits
CTL_SHARE <- 1 / 3
WORLDS <- list(
  W0 = list(kc = c(0, 0, 0), ko = c(0, 0, 0), shape = "lin"),
  W1 = list(kc = rep(0.8, 3), ko = rep(0.4, 3), shape = "lin"),
  W2 = list(kc = c(0.3, 0.8, 1.3), ko = c(0.1, 0.4, 0.7), shape = "lin"),
  W3 = list(kc = rep(0.8, 3), ko = rep(0.4, 3), shape = "thresh"))
# "thresh": no effect below average balance, scaled so its linear projection on the real 200
# scores has slope 1; W3's kc and ko then give the same projected slopes as W1's. (Astra's
# review: the earlier 1.6 * max(x, 0) gave W3 slopes of 0.64 and 0.32.)
HINGE <- with(P, var(zunit_lensyn) / cov(zunit_lensyn, pmax(zunit_lensyn, 0)))
shape_f <- function(x, shape) if (shape == "lin") x else HINGE * pmax(x, 0)

code_num <- function(yes, q4) {  # 1 no opposition, 2 context, 3 opposites, 4 Q4 unsure
  ifelse(!yes, 1L, ifelse(q4 == "context", 2L, ifelse(q4 == "opposites", 3L, 4L)))
}

human <- function(p, O, truth, n) {
  yes <- rbinom(n, 1, ifelse(O == 1, p$sensO, 1 - p$specO)) == 1
  conv <- rbinom(n, 1, ifelse(truth, p$sensL, 1 - p$specL)) == 1
  q4 <- ifelse(conv, "opposites", "context")
  q4[yes & runif(n) < p$q4u] <- "unsure"
  code_num(yes, q4)
}

modal <- function(v) { t <- table(v); if (sum(t == max(t)) > 1) NA_character_ else names(t)[which.max(t)] }

# A model's modal code from its runs. fo, fc: offsets on the opposition and "opposites" logits
# (form effect, and for rewrites the effect of rewriting).
model_code <- function(p, O, truth, eO, eL, sO, sL, fo, fc) {
  n <- length(O)
  lo <- qlogis(ifelse(O == 1, p$sensO, 1 - p$specO)) + LAM * eO + sO + fo
  lc <- qlogis(ifelse(truth, p$sensL, 1 - p$specL)) + LAM * eL + sL + fc
  yes <- matrix(rbinom(n * RUNS, 1, plogis(lo)), n) == 1
  conv <- matrix(rbinom(n * RUNS, 1, plogis(lc)), n) == 1
  q1 <- rowSums(yes) >= 2
  q4 <- vapply(seq_len(n), function(i) {
    if (!q1[i]) return("")
    m <- modal(ifelse(conv[i, yes[i, ]], "opposites", "context"))
    if (is.na(m)) "unsure" else m
  }, character(1))
  code_num(q1, q4)
}

simulate <- function(w, beta, ft, ext, flags = list()) {
  M <- max(ext, ft)
  idx <- c(seq_len(N0), sample.int(N0, M, replace = TRUE))
  N <- length(idx)
  x <- P$zunit_lensyn[idx]; gi <- as.integer(P$genre)[idx]; Fm <- Fm0[idx, , drop = FALSE]
  u <- rnorm(max(as.integer(P$genre)), 0, 0.5)[gi]
  a <- uniroot(function(a) mean(plogis(a + beta * x[1:N0] + u[1:N0])) - 0.14, c(-15, 10))$root
  O <- rbinom(N, 1, 0.5)
  L <- rbinom(N, 1, plogis(a + beta * x + u))
  truth <- O == 1 & L == 1
  RH <- matrix(0L, N, 3)
  for (k in 1:2) RH[1:N0, k] <- human(HUM[[k]], O[1:N0], truth[1:N0], N0)
  disputed <- RH[1:N0, 1] != RH[1:N0, 2]
  agreed <- which(!disputed)
  adj <- c(which(disputed), agreed[sample.int(length(agreed), min(17L, length(agreed)))])
  RH[adj, 3] <- human(ADJ, O[adj], truth[adj], length(adj))
  eO <- rnorm(N); eL <- rnorm(N)
  J <- ft
  par <- if (J) N0 + seq_len(J) else integer(0)
  ctl <- if (J) sample(rep(c(TRUE, FALSE), c(round(J * CTL_SHARE), J - round(J * CTL_SHARE)))) else logical(0)
  xr <- if (J) ifelse(ctl, x[par] + rnorm(J, 0, 0.15), x[par] - runif(J, 0.5, 1.5)) else numeric(0)
  RM <- matrix(0L, N, 3); RMr <- matrix(0L, J, 3)
  for (k in 1:3) {
    sO <- rnorm(N, 0, MODEL_SD); sL <- rnorm(N, 0, MODEL_SD)
    RM[, k] <- model_code(MOD[[k]], O, truth, eO, eL, sO, sL,
                          w$ko[k] * shape_f(x, w$shape), w$kc[k] * shape_f(x, w$shape))
    if (J) RMr[, k] <- model_code(MOD[[k]], O[par], truth[par], eO[par], eL[par], sO[par], sL[par],
                                  w$ko[k] * shape_f(xr, w$shape) + REWRITE[["do"]],
                                  w$kc[k] * shape_f(xr, w$shape) + REWRITE[["dc"]])
  }
  rw <- integer(N); if (J) rw[par] <- seq_len(J)
  fl <- modifyList(list(form_free = 1L, ver_free = 1L, dep = 1L, kap_sd = 1, lor_sd = 3), flags)
  d <- c(list(N = N, CH = 3, CM = 3, x = x, K = ncol(Fm), F = Fm, G = max(as.integer(P$genre)), g = gi,
              RH = RH, RM = RM, J = J, rw = rw, xr = as.array(xr), RMr = RMr,
              prior_b_sd = CF_PRIOR_B[["primary"]], prior_acc_sd = CF_PRIOR_ACC[["primary"]],
              mu_acc = unname(CF_PRIOR_MU[c("fa", "dsens", "fc", "dconv")]), mu_t = -2, sd_t = 1), fl)
  list(d = d, par = par, ctl = ctl, n_true = sum(truth))
}

# Within-pair benchmark (no Stan): for each model, the pairs whose two versions' codes differ,
# regressed on the change in balance, with an intercept for the effect of rewriting. A ceiling
# on what the rewrites alone say about the models' reaction to form.
bench_one <- function(w, ft) {
  s <- simulate(w, 0, ft, 0)
  co <- s$d$RM[s$par, , drop = FALSE]; cr <- s$d$RMr
  dx <- s$d$xr - s$d$x[s$par]
  rows <- do.call(rbind, lapply(1:3, function(k) data.frame(co = co[, k], cr = cr[, k], dx = dx)))
  # Logistic regression with normal(0, 2.5) priors on both coefficients (few discordant pairs
  # separate an unpenalised fit), mode and Laplace SE.
  fitb <- function(d, y) {
    if (nrow(d) < 3) return(c(est = NA, se = NA))
    X <- cbind(1, d$dx)
    nlp <- function(b) { e <- X %*% b; -sum(y * e - log1p(exp(e))) + sum(b^2) / (2 * 2.5^2) }
    o <- optim(c(0, 0), nlp, method = "BFGS", hessian = TRUE)
    c(est = o$par[2], se = sqrt(solve(o$hessian)[2, 2]))
  }
  dc <- rows[rows$co %in% 2:3 & rows$cr %in% 2:3 & rows$co != rows$cr, ]
  do <- rows[(rows$co == 1) != (rows$cr == 1), ]
  c(conv = fitb(dc, as.integer(dc$cr == 3)), opp = fitb(do, as.integer(do$cr != 1)),
    n_conv = nrow(dc), n_opp = nrow(do))
}

if (MODE == "bench") {
  set.seed(20261127)
  R <- 300
  out <- do.call(rbind, lapply(names(WORLDS), function(wn) do.call(rbind, lapply(c(60, 105, 150), function(ft) {
    b <- t(replicate(R, bench_one(WORLDS[[wn]], ft)))
    data.frame(world = wn, ft = ft, rewrites_lowering = ft - round(ft * CTL_SHARE),
               conv_est = mean(b[, "conv.est"], na.rm = TRUE), conv_se = mean(b[, "conv.se"], na.rm = TRUE),
               conv_excl0 = mean(abs(b[, "conv.est"] / b[, "conv.se"]) > 1.96, na.rm = TRUE),
               n_conv = mean(b[, "n_conv"]),
               opp_est = mean(b[, "opp.est"], na.rm = TRUE), opp_se = mean(b[, "opp.se"], na.rm = TRUE),
               opp_excl0 = mean(abs(b[, "opp.est"] / b[, "opp.se"]) > 1.96, na.rm = TRUE),
               n_opp = mean(b[, "n_opp"]))
  }))))
  out[, -(1:3)] <- round(out[, -(1:3)], 2)
  options(width = 200)
  print(out, row.names = FALSE)
  write.table(out, file.path(here, "results", "formtest2_bench.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
  quit(save = "no")
}

# Design variants of the benchmark (no Stan), on the rewrites only: keep every run instead of
# the modal code, with RUNS_B runs per version; originals with P(opposition) pO instead of 0.5
# (antithesis pairs, an assumption); more rewrites (a wider pool). Conditional logistic
# regression within each pair and model, over runs, with a term for the rewrite and one for the
# version's balance.
# effect_scale: what the form and rewrite effects are multiplied by. effect_scale = sharp keeps
# them fixed on the latent scale (they grow on the run scale as runs get more consistent);
# effect_scale = 1 keeps them fixed on the run scale (Astra's review, finding 1).
bench_runs <- function(w, ft, runs, pO, sharp = 1, effect_scale = sharp) {
  O <- rbinom(ft, 1, pO)
  idx <- sample.int(N0, ft, replace = TRUE)
  x <- P$zunit_lensyn[idx]
  u <- rnorm(max(as.integer(P$genre)), 0, 0.5)[as.integer(P$genre)[idx]]
  a <- uniroot(function(a) mean(plogis(a + u)) - 0.14, c(-15, 10))$root
  truth <- O == 1 & rbinom(ft, 1, plogis(a + u)) == 1
  ctl <- sample(rep(c(TRUE, FALSE), c(round(ft * CTL_SHARE), ft - round(ft * CTL_SHARE))))
  xr <- ifelse(ctl, x + rnorm(ft, 0, 0.15), x - runif(ft, 0.5, 1.5))
  eO <- rnorm(ft); eL <- rnorm(ft)
  rows <- list()
  for (k in 1:3) {
    p <- MOD[[k]]; sO <- rnorm(ft, 0, MODEL_SD); sL <- rnorm(ft, 0, MODEL_SD)
    for (v in 0:1) {
      xv <- if (v) xr else x
      lo <- sharp * (qlogis(ifelse(O == 1, p$sensO, 1 - p$specO)) + LAM * eO + sO) +
        effect_scale * (w$ko[k] * shape_f(xv, w$shape) + v * REWRITE[["do"]])
      lc <- sharp * (qlogis(ifelse(truth, p$sensL, 1 - p$specL)) + LAM * eL + sL) +
        effect_scale * (w$kc[k] * shape_f(xv, w$shape) + v * REWRITE[["dc"]])
      yes <- matrix(rbinom(ft * runs, 1, plogis(lo)), ft)
      conv <- matrix(rbinom(ft * runs, 1, plogis(lc)), ft)
      rows[[length(rows) + 1]] <- data.frame(pm = rep(paste(k, seq_len(ft)), runs), rw = v, xv = rep(xv, runs),
                                             run = rep(seq_len(runs), each = ft),
                                             yes = as.vector(yes), conv = as.vector(conv))
    }
  }
  d <- do.call(rbind, rows)
  cl <- function(f, dd) {
    r <- tryCatch(suppressWarnings(survival::clogit(f, data = dd)), error = function(e) NULL)
    if (is.null(r) || !is.finite(coef(r)["xv"]) || sqrt(vcov(r)["xv", "xv"]) > 20) return(c(est = NA, se = NA))
    c(est = unname(coef(r)["xv"]), se = sqrt(vcov(r)["xv", "xv"]))
  }
  # The modal-code design on the same draw: each version's modal code over its first 3 runs,
  # then the flips between versions, as in bench_one().
  m3 <- d[d$run <= 3, ]
  mc <- aggregate(cbind(yes, conv_yes = conv * yes) ~ pm + rw + xv, m3, sum)
  mc$code <- ifelse(mc$yes < 2, 1L, ifelse(2 * mc$conv_yes > mc$yes, 3L, ifelse(2 * mc$conv_yes < mc$yes, 2L, 4L)))
  w2 <- merge(mc[mc$rw == 0, c("pm", "xv", "code")], mc[mc$rw == 1, c("pm", "xv", "code")], by = "pm")
  mb <- data.frame(co = w2$code.x, cr = w2$code.y, dx = w2$xv.y - w2$xv.x)
  pen <- function(dd, y) {
    if (nrow(dd) < 3) return(c(est = NA, se = NA))
    X <- cbind(1, dd$dx)
    nlp <- function(b) { e <- X %*% b; -sum(y * e - log1p(exp(e))) + sum(b^2) / (2 * 2.5^2) }
    o <- optim(c(0, 0), nlp, method = "BFGS", hessian = TRUE)
    c(est = o$par[2], se = sqrt(solve(o$hessian)[2, 2]))
  }
  dcm <- mb[mb$co %in% 2:3 & mb$cr %in% 2:3 & mb$co != mb$cr, ]
  dom <- mb[(mb$co == 1) != (mb$cr == 1), ]
  c(conv = cl(conv ~ rw + xv + strata(pm), d[d$yes == 1, ]), opp = cl(yes ~ rw + xv + strata(pm), d),
    mconv = pen(dcm, as.integer(dcm$cr == 3)), mopp = pen(dom, as.integer(dom$cr != 1)))
}

if (MODE == "bench2") {
  # sharp: run-to-run consistency. 1 is sim_panel.R's; 3 matches Muse's runs on the 200 (Q1
  # identical on 84% of pairs, Q4 on 90%), and 5 stands in for Claude's (89%, 95%).
  # First version (results/formtest2_bench_runs.tsv, reviewed by Astra): effect_scale = sharp
  # only. This version adds effect_scale = 1, and counts failed fits as not detected.
  set.seed(20261128)
  R <- 200
  V <- rbind(expand.grid(ft = 150, runs = c(3, 10), pO = 0.85, sharp = c(3, 5), es = c("latent", "run"),
                         stringsAsFactors = FALSE),
             expand.grid(ft = 300, runs = 10, pO = 0.85, sharp = c(3, 5), es = "run", stringsAsFactors = FALSE))
  V$effect_scale <- ifelse(V$es == "run", 1, V$sharp)
  det <- function(e, se) mean(!is.na(e) & abs(e / se) > 1.96)
  out <- do.call(rbind, lapply(c("W0", "W1"), function(wn) do.call(rbind, lapply(seq_len(nrow(V)), function(i) {
    b <- t(replicate(R, bench_runs(WORLDS[[wn]], V$ft[i], V$runs[i], V$pO[i], V$sharp[i], V$effect_scale[i])))
    data.frame(world = wn, V[i, ],
               true_conv = if (wn == "W1") 0.8 * V$effect_scale[i] else 0, conv_est = mean(b[, "conv.est"], na.rm = TRUE),
               conv_se = median(b[, "conv.se"], na.rm = TRUE), conv_det = det(b[, "conv.est"], b[, "conv.se"]),
               conv_failed = mean(is.na(b[, "conv.est"])),
               true_opp = if (wn == "W1") 0.4 * V$effect_scale[i] else 0, opp_est = mean(b[, "opp.est"], na.rm = TRUE),
               opp_se = median(b[, "opp.se"], na.rm = TRUE), opp_det = det(b[, "opp.est"], b[, "opp.se"]),
               opp_failed = mean(is.na(b[, "opp.est"])),
               modal_conv_det = det(b[, "mconv.est"], b[, "mconv.se"]), modal_opp_det = det(b[, "mopp.est"], b[, "mopp.se"]))
  }))))
  num <- setdiff(names(out), c("world", "es", names(V)))
  out[num] <- round(out[num], 2)
  options(width = 220)
  print(out, row.names = FALSE)
  write.table(out, file.path(here, "results", "formtest2_bench_runs_v2.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
  quit(save = "no")
}

model <- local({
  sm <- NULL
  function() { if (is.null(sm)) { rstan_options(auto_write = TRUE); sm <<- stan_model(file.path(here, "formtest2.stan")) }; sm }
})

# Inits at the prior centres, jittered; part of the procedure if the real fit uses this model.
init_fn <- function(d) function() {
  j <- function(n, c = 0) c + runif(n, -0.3, 0.3)
  a1 <- function(v) array(v, dim = length(v))
  list(a0 = j(1), b0 = j(1), d0 = a1(j(d$K)), a1 = j(1, -1.8), beta = j(1), gam = a1(j(d$K)), tau = j(1, 0.5),
       zg = a1(j(d$G)), fa = a1(j(d$CH, d$mu_acc[1])), dsens = a1(j(d$CH, d$mu_acc[2])),
       fc = a1(j(d$CH, d$mu_acc[3])), dconv = a1(j(d$CH, d$mu_acc[4])),
       mfa = a1(j(d$CM, d$mu_acc[1])), mdsens = a1(j(d$CM, d$mu_acc[2])),
       mfc = a1(j(d$CM, d$mu_acc[3])), mdconv = a1(j(d$CM, d$mu_acc[4])), t = a1(j(6, d$mu_t)),
       kap = a1(j(d$form_free)), kapo = a1(j(d$form_free)), vc = a1(j(d$ver_free)), vo = a1(j(d$ver_free)),
       lor_o = a1(j(d$dep, 1)), lor_c = a1(j(d$dep, 1)))
}

if (MODE == "check") {
  # 1. pair_lp: independence at psi = 1; each version's marginal reading kept; the original's
  #    reports enter once.
  expose_stan_functions(model())
  set.seed(1)
  ls <- function(v) log(sum(exp(v)))
  worst <- c(indep = 0, marg_o = 0, marg_r = 0)
  for (r in 1:200) {
    lTo <- log(prop.table(rgamma(3, 1))); lTr <- log(prop.table(rgamma(3, 1)))
    lmo <- rnorm(3, -3, 2); lmr <- rnorm(3, -3, 2)
    po <- exp(rnorm(1, 0, 2)); pc <- exp(rnorm(1, 0, 2))
    worst["indep"] <- max(worst["indep"], abs(pair_lp(lTo, lTr, lmo, lmr, 1, 1) - (ls(lTo + lmo) + ls(lTr + lmr))))
    worst["marg_o"] <- max(worst["marg_o"], abs(pair_lp(lTo, lTr, lmo, rep(0, 3), po, pc) - ls(lTo + lmo)))
    worst["marg_r"] <- max(worst["marg_r"], abs(pair_lp(lTo, lTr, rep(0, 3), lmr, po, pc) - ls(lTr + lmr)))
  }
  print(signif(worst, 3))
  # 2. With every flag off and J = 0, the log density equals panel.stan's (kap_free = 0) at random
  #    points.
  set.seed(2)
  s <- simulate(WORLDS$W0, 0, 0, 0, list(form_free = 0L, ver_free = 0L, dep = 0L))
  d2 <- s$d
  dp <- d2[c("N", "CH", "CM", "x", "K", "F", "G", "g", "RH", "RM", "prior_b_sd", "prior_acc_sd", "mu_acc", "mu_t", "sd_t")]
  dp$kap_free <- 0L
  f2 <- sampling(model(), data = d2, chains = 1, iter = 20, refresh = 0, seed = 3)
  fp <- sampling(stan_model(file.path(here, "panel.stan")), data = dp, chains = 1, iter = 20, refresh = 0, seed = 3)
  stopifnot(get_num_upars(f2) == get_num_upars(fp))
  dev <- max(vapply(1:20, function(r) {
    u <- rnorm(get_num_upars(f2), 0, 1)
    abs(log_prob(f2, u) - log_prob(fp, u))
  }, numeric(1)))
  cat("max |log p(formtest2) - log p(panel)| over 20 points:", signif(dev, 3), "\n")
  quit(save = "no")
}

one_fit <- function(cell, draw) {
  seed <- 20261129L + 1000L * cell$k + as.integer(draw)
  set.seed(seed)
  fl <- if (is.null(cell$flags) || is.na(cell$flags)) list() else eval(parse(text = cell$flags))
  sim <- simulate(WORLDS[[cell$world]], cell$beta, cell$ft, cell$ext, fl)
  t0 <- Sys.time()
  fit <- tryCatch(suppressWarnings(sampling(model(), data = sim$d, chains = ST$chains, iter = ST$iter, cores = 1,
                                            refresh = 0, seed = seed, init = init_fn(sim$d),
                                            control = list(adapt_delta = ST$adapt_delta))),
                  error = function(e) e)
  secs <- as.numeric(Sys.time() - t0, units = "secs")
  base <- data.frame(stage = cell$stage, world = cell$world, beta = cell$beta, ft = cell$ft, ext = cell$ext,
                     flags = if (is.null(cell$flags)) NA else cell$flags, draw = draw, N = sim$d$N, J = sim$d$J,
                     secs = secs, stringsAsFactors = FALSE)
  if (inherits(fit, "error")) return(cbind(base, msg = conditionMessage(fit)))
  pars <- c("beta", "b0", if (sim$d$form_free) c("kap", "kapo"), if (sim$d$dep) c("lor_o", "lor_c"),
            if (sim$d$ver_free) c("vc", "vo"))
  ex <- rstan::extract(fit, pars = pars)
  q <- function(v) c(est = median(v), sd = sd(v), lo = unname(quantile(v, 0.025)), hi = unname(quantile(v, 0.975)))
  st <- unlist(lapply(pars, function(p) setNames(q(as.vector(ex[[p]])), paste0(p, "_", c("est", "sd", "lo", "hi")))))
  s <- summary(fit)$summary
  s <- s[!grepl("^T\\[|^lp__", rownames(s)), , drop = FALSE]
  cbind(base, as.data.frame(as.list(st)), rhat = max(s[, "Rhat"], na.rm = TRUE),
        rhat_par = rownames(s)[which.max(s[, "Rhat"])], ndiv = rstan::get_num_divergent(fit), msg = "",
        stringsAsFactors = FALSE)
}

# Stages. "matched": W0 and W1 (the form effect the fit assumes). "mismatch": W2 and W3, at
# beta = 0, run after "matched". 20 draws where a false positive is possible (a form effect and
# beta = 0), 10 elsewhere.
STAGES <- list(
  matched = rbind(
    expand.grid(world = c("W0", "W1"), beta = c(0, 0.75), fe = c("0/0", "0/1000", "75/1000", "150/1000"),
                flags = NA_character_, stringsAsFactors = FALSE),
    data.frame(world = "W1", beta = 0, fe = "0/1000", flags = "list(kap_sd = 2)", stringsAsFactors = FALSE)),
  mismatch = expand.grid(world = c("W2", "W3"), beta = 0, fe = c("0/0", "0/1000", "75/1000", "150/1000"),
                         flags = NA_character_, stringsAsFactors = FALSE))
cells_for <- function(stage) {
  g <- STAGES[[stage]]
  g$ft <- as.integer(sub("/.*", "", g$fe)); g$ext <- as.integer(sub(".*/", "", g$fe)); g$fe <- NULL
  g$stage <- stage
  g$k <- seq_len(nrow(g)) + if (stage == "mismatch") 100L else 0L
  g$draws <- ifelse(g$world != "W0" & g$beta == 0, 20L, 10L)
  g
}

if (MODE == "time") {
  g <- cells_for("matched")
  for (i in which(g$world == "W1" & g$beta == 0 & is.na(g$flags) & g$ext == 1000)) {
    r <- one_fit(g[i, ], 1)
    print(r[, intersect(c("ft", "ext", "N", "J", "secs", "beta_est", "beta_sd", "kap_est", "kap_sd",
                          "lor_c_est", "vc_est", "rhat", "rhat_par", "ndiv", "msg"), names(r))])
  }
  quit(save = "no")
}

if (MODE == "run") {
  stage <- args[2]
  g <- cells_for(stage)
  jobs <- do.call(rbind, lapply(seq_len(nrow(g)), function(i) data.frame(i = i, draw = seq_len(g$draws[i]))))
  jobs <- jobs[order(-g$ext[jobs$i], -g$ft[jobs$i]), ]  # longest first
  invisible(model())
  t0 <- Sys.time()
  res <- mclapply(seq_len(nrow(jobs)), function(r) tryCatch(one_fit(g[jobs$i[r], ], jobs$draw[r]), error = function(e) NULL),
                  mc.cores = CORES, mc.preschedule = FALSE)
  res <- res[!vapply(res, is.null, logical(1))]
  cols <- unique(unlist(lapply(res, names)))
  d <- do.call(rbind, lapply(res, function(x) { x[setdiff(cols, names(x))] <- NA; x[cols] }))
  f <- file.path(here, "results", sprintf("formtest2_%s_draws.tsv", stage))
  write.table(d, f, sep = "\t", row.names = FALSE, quote = FALSE)
  cat(nrow(d), "of", nrow(jobs), "fits in", format(Sys.time() - t0), "->", f, "\n")
}
