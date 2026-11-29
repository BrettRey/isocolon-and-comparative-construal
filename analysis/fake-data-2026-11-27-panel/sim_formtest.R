# Fake data sizing the form-sensitivity test (analysis/llm-coding-2026-11-27/FORM-TEST.md,
# approved by Brett 2026-11-27: "2 approve"). Draft; not a logged arm.
#
# Question: how many rewritten pairs does the form test need before pairs coded only by the
# models (the extension) add useful precision about beta, the balance effect on conventional
# antonymy, without faking it when the models' reading rises with balance?
#
# Uses the real round-2 pairs and their whole-unit length+syntax balance (stage 2's
# cache/scored/pairs.tsv). No round-2 codes are read and nothing is joined.
#
# Each draw:
#   1. pairs: the real 200, plus M = max(EXT, FT) model-only pairs resampled from the 200's rows
#      (balance, construction marker and genre together);
#   2. truth as in sim_panel.R: O ~ Bern(0.5); L | O with logit a + beta * z + genre effect,
#      a set so P(L | O) is about 0.14 on the 200;
#   3. coders A and B, and the adjudicator H on the 200 only, as in sim_panel.R;
#   4. three models, three runs each, on every pair, as in sim_panel.R: a shared misreading
#      (lam 2) and a per-model pair effect (sd 0.7) on the report logits, and in the W3-like
#      world kappa * balance on the "opposites" logit;
#   5. FT rewrites, on the first FT model-only pairs: balance lowered by U(0.5, 1.5) SD, same
#      meaning, so the same truth, the same shared misreading and the same per-model pair
#      effects; new run noise; the kappa term uses the rewrite's balance. The fit treats a
#      rewrite's reading as independent of its original's given the state, so it doesn't
#      share this mechanism (the per-pair effects carry over in the simulation, not the fit).
# Fit: formtest.stan, kap free (normal(0, 1)), the module's priors, reading logits normal(-2, 1).
#
# Run from the project root:
#   Rscript analysis/fake-data-2026-11-27-panel/sim_formtest.R time
#   Rscript analysis/fake-data-2026-11-27-panel/sim_formtest.R run DRAWS

suppressPackageStartupMessages(library(parallel))
source("analysis/coded-sample-2026-11-26/coded_fit.R")
here <- "analysis/fake-data-2026-11-27-panel"
args <- commandArgs(trailingOnly = TRUE)
MODE <- if (length(args)) args[1] else "time"
DRAWS <- if (length(args) > 1) as.integer(args[2]) else 2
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

# A model's modal code from its runs, given the pair-level effects and the balance used in the
# kappa term.
model_code <- function(p, O, truth, eO, eL, sO, sL, xk, kappa) {
  n <- length(O)
  lo <- qlogis(ifelse(O == 1, p$sensO, 1 - p$specO)) + LAM * eO + sO
  lc <- qlogis(ifelse(truth, p$sensL, 1 - p$specL)) + LAM * eL + kappa * xk + sL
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

simulate <- function(kappa, beta, ft, ext) {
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
  adj <- c(which(disputed), sample(which(!disputed), min(17, sum(!disputed))))
  RH[adj, 3] <- human(ADJ, O[adj], truth[adj], length(adj))
  eO <- rnorm(N); eL <- rnorm(N)
  RM <- matrix(0L, N, 3)
  J <- ft
  par <- if (J) N0 + seq_len(J) else integer(0)
  xr <- if (J) x[par] - runif(J, 0.5, 1.5) else numeric(0)
  RMr <- matrix(0L, J, 3)
  for (k in 1:3) {
    sO <- rnorm(N, 0, MODEL_SD); sL <- rnorm(N, 0, MODEL_SD)
    RM[, k] <- model_code(MOD[[k]], O, truth, eO, eL, sO, sL, x, kappa)
    if (J) RMr[, k] <- model_code(MOD[[k]], O[par], truth[par], eO[par], eL[par], sO[par], sL[par], xr, kappa)
  }
  list(d = list(N = N, CH = 3, CM = 3, x = x, K = ncol(Fm), F = Fm, G = max(as.integer(P$genre)), g = gi,
                RH = RH, RM = RM, J = J, par = as.array(par), xr = as.array(xr), RMr = RMr,
                prior_b_sd = CF_PRIOR_B[["primary"]], prior_acc_sd = CF_PRIOR_ACC[["primary"]],
                mu_acc = unname(CF_PRIOR_MU[c("fa", "dsens", "fc", "dconv")]), mu_t = -2, sd_t = 1, kap_sd = 1),
       n_true = sum(truth), dx = if (J) mean(x[par] - xr) else NA)
}

model <- local({
  sm <- NULL
  function() { if (is.null(sm)) { rstan_options(auto_write = TRUE); sm <<- stan_model(file.path(here, "formtest.stan")) }; sm }
})

GRID <- expand.grid(kappa = c(0, 0.8), beta = c(0, 0.75), ft = c(0, 50, 100, 200), ext = c(0, 500, 2000))

one_draw <- function(k, draw) {
  g <- GRID[k, ]
  seed <- 20261128L + 1000L * k + as.integer(draw)
  set.seed(seed)
  sim <- simulate(g$kappa, g$beta, g$ft, g$ext)
  t0 <- Sys.time()
  fit <- tryCatch(suppressWarnings(sampling(model(), data = sim$d, chains = ST$chains, iter = ST$iter, cores = 1,
                                            refresh = 0, seed = seed, control = list(adapt_delta = ST$adapt_delta))),
                  error = function(e) e)
  secs <- as.numeric(Sys.time() - t0, units = "secs")
  base <- data.frame(kappa = g$kappa, beta = g$beta, ft = g$ft, ext = g$ext, draw = draw, N = sim$d$N, J = sim$d$J,
                     secs = secs)
  if (inherits(fit, "error")) return(cbind(base, msg = conditionMessage(fit)))
  ex <- rstan::extract(fit, pars = c("beta", "kap"))
  s <- summary(fit, pars = c("a0", "b0", "a1", "beta", "tau", "kap", "t", "fa", "dsens", "fc", "dconv",
                             "mfa", "mdsens", "mfc", "mdconv"))$summary
  cbind(base, est = median(ex$beta), sd = sd(ex$beta), lo = unname(quantile(ex$beta, 0.025)),
        hi = unname(quantile(ex$beta, 0.975)), kap = median(ex$kap), kap_sd = sd(ex$kap),
        kap_lo = unname(quantile(ex$kap, 0.025)), kap_hi = unname(quantile(ex$kap, 0.975)),
        rhat = max(s[, "Rhat"], na.rm = TRUE), ndiv = rstan::get_num_divergent(fit), msg = "")
}

invisible(model())

if (MODE == "time") {
  for (k in which(GRID$kappa == 0.8 & GRID$beta == 0.75 & ((GRID$ft == 200 & GRID$ext %in% c(0, 2000)) |
                                                           (GRID$ft == 0 & GRID$ext == 500)))) {
    r <- one_draw(k, 1)
    print(r[, intersect(c("ft", "ext", "N", "J", "secs", "est", "sd", "kap", "kap_sd", "rhat", "ndiv", "msg"), names(r))])
  }
  quit(save = "no")
}

if (MODE == "run") {
  cells <- if (length(args) > 2) eval(parse(text = args[3])) else seq_len(nrow(GRID))
  jobs <- expand.grid(k = cells, draw = seq_len(DRAWS))
  jobs <- jobs[order(-GRID$ext[jobs$k], -GRID$ft[jobs$k]), ]  # longest first
  t0 <- Sys.time()
  res <- mclapply(seq_len(nrow(jobs)), function(i) tryCatch(one_draw(jobs$k[i], jobs$draw[i]), error = function(e) NULL),
                  mc.cores = CORES, mc.preschedule = FALSE)
  res <- res[!vapply(res, is.null, logical(1))]
  cols <- unique(unlist(lapply(res, names)))
  d <- do.call(rbind, lapply(res, function(x) { x[setdiff(cols, names(x))] <- NA; x[cols] }))
  f <- file.path(here, "results", sprintf("formtest_draws_%d.tsv", DRAWS))
  write.table(d, f, sep = "\t", row.names = FALSE, quote = FALSE)
  cat(nrow(d), "fits in", format(Sys.time() - t0), "->", f, "\n")
}
