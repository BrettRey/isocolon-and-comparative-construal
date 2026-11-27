# Fake data for the rater panel: does adding three LLM raters that share their errors
# mislead the pooled error model (analysis/coded-sample-2026-11-26/pooled.stan)?
#
# Prompted by a side agent's note (2026-11-27): models trained on similar text may make the
# same mistakes; a model that assumes independent errors would count one shared reading three
# times and judge the two human coders unreliable. Not yet a logged amendment: Brett hasn't
# agreed the change (see the README).
#
# Uses the real round-2 pairs and their whole-unit length+syntax balance scores (stage 2's
# cache/scored/pairs.tsv). No round-2 codes are read and nothing is joined.
#
# Each draw:
#   1. truth as in stage 2: opposition O ~ Bern(0.5); conventional antonymy L | O with
#      logit P = a + beta * z + genre effect (sd 0.5), P(L | O) about 0.14;
#   2. coders A (Cathal-like) and B (Rency-like) at stage 2's S1 rates, errors independent;
#   3. adjudicator H codes every pair on which A and B give different classes, plus 17 agreed
#      pairs at random (PROTOCOL.md section 2), at middling rates;
#   4. three models, three runs each. The shared error is a continuous per-pair misreading
#      (eO, eL ~ N(0, 1), the same for every model, scaled by lam), plus a per-model pair
#      effect shared by that model's runs (sd 0.7), on the logit of each report. In W3 the
#      models' "opposites" logit also rises with balance (kappa * z). The fits below have no
#      such layer, so a fit that copes isn't just recovering its own assumptions;
#   5. a model's code is the modal answer over its runs (PROTOCOL.md section 6).
# Worlds: W1 model errors independent between models; W2 a shared misreading; W3 a shared
# misreading that rises with balance, at beta = 0 (the case that would fake an effect).
# Fits, all through the module's cf_fit_pooled():
#   h2     A, B (the registered pooled arm)
#   h3     A, B, H
#   naive  A, B, H and the three models' modal codes as independent raters
#   naiveX A, B and the three models (no adjudicator found)
#   dep    A, B, H and the models through panel.stan: the models share one machine reading
#   depk   the same, with that reading's "opposites" free to rise with balance (kap)
#   depkX  depk without the adjudicator
#
# Run from the project root:
#   Rscript analysis/fake-data-2026-11-27-panel/sim_panel.R smoke
#   Rscript analysis/fake-data-2026-11-27-panel/sim_panel.R run DRAWS      # h2, h3, naive, naiveX
#   Rscript analysis/fake-data-2026-11-27-panel/sim_panel.R smokedep
#   Rscript analysis/fake-data-2026-11-27-panel/sim_panel.R dep DRAWS      # dep, depk, depkX (same draws)

suppressPackageStartupMessages(library(parallel))
source("analysis/coded-sample-2026-11-26/coded_fit.R")
here <- "analysis/fake-data-2026-11-27-panel"
args <- commandArgs(trailingOnly = TRUE)
MODE <- if (length(args)) args[1] else "smoke"
DRAWS <- if (length(args) > 1) as.integer(args[2]) else 10
CORES <- 8
SIM_SETTINGS <- list(chains = 2, iter = 1000, adapt_delta = 0.95, seed = 1)
dir.create(file.path(here, "results"), showWarnings = FALSE)

P <- cf_prepare_pairs(read.delim("analysis/fake-data-2026-11-26/cache/scored/pairs.tsv", stringsAsFactors = FALSE))
N <- nrow(P)
z <- P$zunit_lensyn
gi <- as.integer(P$genre)

HUM <- list(
  A = list(sensO = 0.85, specO = 0.82, sensL = 0.60, specL = 0.98, q4u = 0.04),
  B = list(sensO = 0.72, specO = 0.84, sensL = 0.85, specL = 0.88, q4u = 0))
ADJ <- list(sensO = 0.80, specO = 0.85, sensL = 0.75, specL = 0.93, q4u = 0.02)
# Model rates are a spread, not the pilot's (its 40 pairs are all antithesis relations).
MOD <- list(
  M1 = list(sensO = 0.88, specO = 0.85, sensL = 0.75, specL = 0.94),
  M2 = list(sensO = 0.85, specO = 0.88, sensL = 0.70, specL = 0.95),
  M3 = list(sensO = 0.90, specO = 0.80, sensL = 0.85, specL = 0.85))
RUNS <- 3
MODEL_SD <- 0.7
WORLDS <- list(
  W1 = list(lam = 0, kappa = 0, betas = c(0, 1.5)),
  W2 = list(lam = 2, kappa = 0, betas = c(0, 1.5)),
  W3 = list(lam = 2, kappa = 0.8, betas = 0))

code_rows <- function(cn, yes, conv, q4u) {
  q4 <- ifelse(conv, "opposites", "context")
  q4[yes & runif(length(yes)) < q4u] <- "unsure"
  data.frame(coder = cn, item_id = P$item_id, opposition = ifelse(yes, "yes", "no"),
             opposites_alone = ifelse(yes, q4, ""), stringsAsFactors = FALSE)
}

human <- function(cn, p, O, truth) {
  yes <- rbinom(N, 1, ifelse(O == 1, p$sensO, 1 - p$specO)) == 1
  conv <- rbinom(N, 1, ifelse(truth, p$sensL, 1 - p$specL)) == 1
  code_rows(cn, yes, conv, p$q4u)
}

modal <- function(v) {  # most frequent value; NA when there's no single most frequent one
  t <- table(v)
  if (sum(t == max(t)) > 1) NA_character_ else names(t)[which.max(t)]
}

model_codes <- function(cn, p, O, truth, eO, eL, w) {
  sO <- rnorm(N, 0, MODEL_SD); sL <- rnorm(N, 0, MODEL_SD)
  lo <- qlogis(ifelse(O == 1, p$sensO, 1 - p$specO)) + w$lam * eO + sO
  lc <- qlogis(ifelse(truth, p$sensL, 1 - p$specL)) + w$lam * eL + w$kappa * z + sL
  yes <- matrix(rbinom(N * RUNS, 1, plogis(lo)), N) == 1
  conv <- matrix(rbinom(N * RUNS, 1, plogis(lc)), N) == 1
  q1 <- apply(yes, 1, function(r) modal(as.character(r))) == "TRUE"
  q4 <- vapply(seq_len(N), function(i) {
    if (!q1[i]) return("")
    m <- modal(ifelse(conv[i, yes[i, ]], "opposites", "context"))
    if (is.na(m)) "unsure" else m
  }, character(1))
  data.frame(coder = cn, item_id = P$item_id, opposition = ifelse(q1, "yes", "no"),
             opposites_alone = q4, stringsAsFactors = FALSE)
}

simulate <- function(w, beta) {
  u <- rnorm(max(gi), 0, 0.5)[gi]
  a <- uniroot(function(a) mean(plogis(a + beta * z + u)) - 0.14, c(-15, 10))$root
  O <- rbinom(N, 1, 0.5)
  L <- rbinom(N, 1, plogis(a + beta * z + u))
  truth <- O == 1 & L == 1
  hc <- lapply(names(HUM), function(cn) human(cn, HUM[[cn]], O, truth))
  cls <- lapply(hc, cf_q4)
  disputed <- cls[[1]] != cls[[2]]
  adj_items <- c(which(disputed), sample(which(!disputed), min(17, sum(!disputed))))
  H <- human("H", ADJ, O, truth)[adj_items, ]
  eO <- rnorm(N); eL <- rnorm(N)
  mc <- lapply(names(MOD), function(cn) model_codes(cn, MOD[[cn]], O, truth, eO, eL, w))
  list(hum = do.call(rbind, hc), H = H, mod = do.call(rbind, mc), truth = truth, O = O,
       n_disputed = sum(disputed))
}

FITS <- list(h2 = c("hum"), h3 = c("hum", "H"), naive = c("hum", "H", "mod"), naiveX = c("hum", "mod"),
             dep = c("hum", "H", "mod"), depk = c("hum", "H", "mod"), depkX = c("hum", "mod"))
PANEL_FITS <- c(dep = 0L, depk = 1L, depkX = 1L)  # panel.stan fits, with kap_free
FIT_SETS <- list(run = c("h2", "h3", "naive", "naiveX"), dep = c("dep", "depk", "depkX"))
ARM <- cf_arms()
ARM <- ARM[ARM$id == "P_pooled_unit_lensyn", ]
stopifnot(nrow(ARM) == 1)

panel_model <- local({
  sm <- NULL
  function() {
    if (is.null(sm)) { rstan_options(auto_write = TRUE); sm <<- stan_model(file.path(here, "panel.stan")) }
    sm
  }
})

# The shared-reading model: humans (A, B, H) report from the state, models (M*) from one
# shared machine reading. Same priors as the registered pooled arm; reading logits normal(-2, 1).
fit_panel <- function(codes, kap_free, st) {
  sd <- cf_pooled_data(codes, P, ARM)
  isM <- grepl("^M", sd$coders)
  d <- list(N = sd$N, CH = sum(!isM), CM = sum(isM), x = sd$x, K = sd$K, F = sd$F, G = sd$G, g = sd$g,
            RH = sd$R[, !isM, drop = FALSE], RM = sd$R[, isM, drop = FALSE],
            prior_b_sd = sd$prior_b_sd, prior_acc_sd = sd$prior_acc_sd,
            mu_acc = unname(CF_PRIOR_MU[c("fa", "dsens", "fc", "dconv")]), mu_t = -2, sd_t = 1,
            kap_free = as.integer(kap_free))
  fit <- tryCatch(suppressWarnings(sampling(panel_model(), data = d, chains = st$chains, iter = st$iter, cores = 1,
                                            refresh = 0, seed = st$seed, control = list(adapt_delta = st$adapt_delta))),
                  error = function(e) e)
  if (inherits(fit, "error")) return(cf_row(NA, n = d$N, n_conv = NA, msg = conditionMessage(fit)))
  pars <- c("a0", "b0", "a1", "beta", "tau", "fa", "dsens", "fc", "dconv", "mfa", "mdsens", "mfc", "mdconv", "t",
            if (kap_free) "kap")
  s <- summary(fit, pars = pars)$summary
  ex <- rstan::extract(fit)
  r <- cf_row(ex$beta, n = d$N, n_conv = sum(d$RH == 3), rhat = max(s[, "Rhat"], na.rm = TRUE),
              ndiv = rstan::get_num_divergent(fit))
  hc <- sd$coders[!isM]
  for (j in seq_along(hc)) {
    r[[paste0("sensO_", hc[j])]] <- median(plogis(ex$fa[, j] + ex$dsens[, j]))
    r[[paste0("specO_", hc[j])]] <- median(1 - plogis(ex$fa[, j]))
    r[[paste0("sensL_", hc[j])]] <- median(plogis(ex$fc[, j] + ex$dconv[, j]))
    r[[paste0("specL_", hc[j])]] <- median(1 - plogis(ex$fc[, j]))
  }
  for (a in 1:3) for (b in 1:3) r[[sprintf("T%d%d", a, b)]] <- median(ex$T[, a, b])
  r$T33_lo <- unname(quantile(ex$T[, 3, 3], 0.05)); r$T33_hi <- unname(quantile(ex$T[, 3, 3], 0.95))
  if (kap_free) { r$kap <- median(ex$kap); r$kap_lo <- unname(quantile(ex$kap, 0.025)); r$kap_hi <- unname(quantile(ex$kap, 0.975)) }
  r
}

one_draw <- function(wname, beta, draw, fits = FIT_SETS$run) {
  seed <- 20261127L + 100000L * match(wname, names(WORLDS)) + 10000L * as.integer(round(beta * 4)) + as.integer(draw)
  set.seed(seed)
  sim <- simulate(WORLDS[[wname]], beta)
  st <- SIM_SETTINGS; st$seed <- seed
  out <- lapply(fits, function(f) {
    codes <- do.call(rbind, sim[FITS[[f]]])
    t0 <- Sys.time()
    r <- if (f %in% names(PANEL_FITS)) fit_panel(codes, PANEL_FITS[[f]], st) else cf_fit_pooled(codes, P, ARM, st)
    r$fit <- f; r$secs <- as.numeric(Sys.time() - t0, units = "secs")
    r
  })
  cols <- unique(unlist(lapply(out, names)))
  r <- do.call(rbind, lapply(out, function(x) { x[setdiff(cols, names(x))] <- NA; x[cols] }))
  r$world <- wname; r$beta <- beta; r$draw <- draw; r$n_disputed <- sim$n_disputed
  r$n_true <- sum(sim$truth)
  # how often the three models' modal classes agree with each other, and with the truth
  m <- split(cf_q4(sim$mod), sim$mod$coder)
  tc <- ifelse(sim$truth, "opposites", ifelse(sim$O == 1, "context", "no opposition"))
  r$mod_all_same <- mean(m[[1]] == m[[2]] & m[[2]] == m[[3]])
  r$mod_q1_same <- mean((m[[1]] == "no opposition") == (m[[2]] == "no opposition") &
                        (m[[2]] == "no opposition") == (m[[3]] == "no opposition"))
  r$mod_right <- mean(unlist(lapply(m, function(v) v == tc)))
  r
}

invisible(cf_pooled_model())
invisible(panel_model())

if (MODE %in% c("smoke", "smokedep")) {
  t0 <- Sys.time()
  r <- one_draw("W2", 0, 1, if (MODE == "smoke") FIT_SETS$run else FIT_SETS$dep)
  print(r[, c("fit", "est", "lo", "hi", "rhat", "ndiv", "secs", "n_disputed", "mod_all_same", "mod_q1_same", "mod_right")])
  print(r[, grep("^(sens|spec)", names(r))])
  cat("smoke in", format(Sys.time() - t0), "\n")
  quit(save = "no")
}

if (MODE %in% names(FIT_SETS)) {
  grid <- do.call(rbind, lapply(names(WORLDS), function(w)
    expand.grid(world = w, beta = WORLDS[[w]]$betas, draw = seq_len(DRAWS), stringsAsFactors = FALSE)))
  t0 <- Sys.time()
  res <- mclapply(seq_len(nrow(grid)), function(k) tryCatch(one_draw(grid$world[k], grid$beta[k], grid$draw[k], FIT_SETS[[MODE]]),
                                                             error = function(e) NULL),
                  mc.cores = CORES, mc.preschedule = FALSE)
  res <- res[!vapply(res, is.null, logical(1))]
  cols <- unique(unlist(lapply(res, names)))
  d <- do.call(rbind, lapply(res, function(x) { x[setdiff(cols, names(x))] <- NA; x[cols] }))
  f <- file.path(here, "results", sprintf("panel_%s_draws_%d.tsv", MODE, DRAWS))
  write.table(d, f, sep = "\t", row.names = FALSE, quote = FALSE)
  cat(nrow(d), "fits from", nrow(grid), "draws in", format(Sys.time() - t0), "->", f, "\n")
}
