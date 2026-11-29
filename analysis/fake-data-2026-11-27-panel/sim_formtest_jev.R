# Fake data for the coders-plus-Jev model with the form-sensitivity test (formtest_jev.stan).
# Draft; not a logged arm. The extension is coded by Jev alone (DECISIONS 2026-11-27), and the
# test rewrites about 150 antithesis pairs and 150 contrast or concession pairs ("both groups").
#
# Uses the real round-2 pairs, their whole-unit length+syntax balance and their relation labels
# (stage 2's cache/scored/pairs.tsv) to build the fake population. No codes are read.
#
# Each draw builds one population, and every design is fitted to that same population:
#   the 200: truth, coders A and B, the adjudicator, Jev;
#   the extension: 158 antithesis pairs resampled from the 200's 130 antithesis rows, and 826
#     contrast or concession pairs resampled from its 50 such rows, coded by Jev only;
#   the test: the first 150 of each group, rewritten. Two thirds lower balance by U(0.5, 1.5) SD,
#     a third are controls (+ N(0, 0.15)). A rewrite keeps its original's truth and Jev's pair
#     effects, gets fresh wording noise, the effect of rewriting itself, and the form effect at
#     its own balance, with the within-pair slope.
# Jev, except in the positive control, isn't generated the way the fit assumes: each wording's
# probability comes from a latent logit plus wording noise, is rounded to two decimals as Jev's
# are, then clipped at 0.005 and 0.995 and averaged on the logit scale. Its spread was set from
# Jev's real outputs on the 200, pooled, with no labels or balance (README).
# Designs: D1 the 200; D2 the 200 and the extension; D3 also the 150 antithesis rewrites; D4
# also the 150 contrast and concession rewrites.
#
# Run from the project root:
#   Rscript analysis/fake-data-2026-11-27-panel/sim_formtest_jev.R time
#   Rscript -e 'source("analysis/fake-data-2026-11-27-panel/sim_formtest_jev.R")' run STAGE [DRAWS] [OUTPUT_DIR]
# source() parses the runner before starting the fits.

suppressPackageStartupMessages(library(parallel))
source("analysis/coded-sample-2026-11-26/coded_fit.R")
here <- "analysis/fake-data-2026-11-27-panel"
source(file.path(here, "sim_formtest_run_counts.R"))
args <- commandArgs(trailingOnly = TRUE)
MODE <- if (length(args)) args[1] else "time"
CORES <- as.integer(Sys.getenv("FORMTEST_CORES", "8"))
ST <- list(chains = 2, iter = 1000, adapt_delta = 0.95)

pair_path <- "analysis/fake-data-2026-11-26/cache/scored/pairs.tsv"
pair_columns <- c("genre", "orig_label", "frame", "unit_words", "unit_composite",
                  "unit_length", "unit_syntax", "unit_lexical")
header <- names(read.delim(pair_path, nrows = 0))
stopifnot(all(pair_columns %in% header))
P <- cf_prepare_pairs(read.delim(pair_path, stringsAsFactors = FALSE,
                               colClasses = ifelse(header %in% pair_columns, NA_character_, "NULL")))
N0 <- nrow(P)
Fm0 <- model.matrix(~ frame, P)[, -1, drop = FALSE]
ANTI <- which(P$orig_label == "adversative-antithesis")
CC <- which(P$orig_label %in% c("adversative-contrast", "adversative-concession"))
GRP0 <- ifelse(seq_len(N0) %in% ANTI, 1L, 2L)  # the 200's other 20 pairs go with group 2
N_EXT <- c(158L, 826L); N_TEST <- c(150L, 150L)

HUM <- list(
  A = list(sensO = 0.85, specO = 0.82, sensL = 0.60, specL = 0.98, q4u = 0.04),
  B = list(sensO = 0.72, specO = 0.84, sensL = 0.85, specL = 0.88, q4u = 0))
ADJ <- list(sensO = 0.80, specO = 0.85, sensL = 0.75, specL = 0.93, q4u = 0.02)

# Jev. Question 1: latent logit by opposition, pair SD, three wording offsets and wording noise.
# Question 4: a level for no antonymy and the separation for conventional antonyms; offsets for
# the four variants (opposites-direction with opposites first or context first, then the
# context direction), from Jev's mean probabilities on the 200 (0.23, 0.20, 0.36, 0.31).
JEV <- list(a1 = c(-1.5, 3.5), sd1 = 1.5, off1 = c(0, -0.1, 0.15), sdw1 = 0.5,
            a4 = -1.2, sd4 = 0.6, off4 = c(0, -0.18, 0.63, 0.41), sdw4 = 0.55)
REWRITE <- c(v1 = -0.2, v4 = -0.2)

# Worlds: form slopes between pairs (b) and within pairs (w), by group (antithesis, other), for
# question 1 (o) and question 4 (c); Jev's antonym separation by group; beta by group.
world <- function(ko = c(0, 0), kc = c(0, 0), kow = ko, kcw = kc, sep = c(1, 1), beta_grp = NULL, control = FALSE,
                  opp_only = FALSE)
  list(ko = ko, kc = kc, kow = kow, kcw = kcw, sep = sep, beta_grp = beta_grp, control = control, opp_only = opp_only)
WORLDS <- list(
  P0 = world(ko = c(0.4, 0.4), kc = c(0.3, 0.3), control = TRUE),   # positive control: the fit's own model
  J0 = world(),
  J1 = world(ko = c(0.4, 0.4), kc = c(0.3, 0.3)),
  J1weak = world(ko = c(0.4, 0.4), kc = c(0.3, 0.3), sep = c(0.5, 0.5)),
  J1strong = world(ko = c(0.4, 0.4), kc = c(0.3, 0.3), sep = c(2, 2)),
  J2 = world(ko = c(0.4, 0.1), kc = c(0.3, 0.1)),                       # form slope differs by group
  J3 = world(ko = c(0.4, 0.4), kc = c(0.3, 0.3), sep = c(1.5, 0.5)),    # Jev's accuracy differs by group
  J4 = world(ko = c(0.4, 0.4), kc = c(0.3, 0.3), kow = c(0.15, 0.15), kcw = c(0.1, 0.1)),  # within != between
  J5 = world(ko = c(0.4, 0.4), kc = c(0.3, 0.3), beta_grp = c(0.75, 0)),  # beta differs by group
  # The form effect on question 4 only where there is an opposition (the fit assumes one slope
  # in every state, so it can learn the slope from the many pairs with none).
  J6 = world(ko = c(0.4, 0.4), kc = c(0.3, 0.3), opp_only = TRUE))

code_num <- function(yes, q4) ifelse(!yes, 1L, ifelse(q4 == "context", 2L, ifelse(q4 == "opposites", 3L, 4L)))
human <- function(p, O, truth, n) {
  yes <- rbinom(n, 1, ifelse(O == 1, p$sensO, 1 - p$specO)) == 1
  conv <- rbinom(n, 1, ifelse(truth, p$sensL, 1 - p$specL)) == 1
  q4 <- ifelse(conv, "opposites", "context")
  q4[yes & runif(n) < p$q4u] <- "unsure"
  code_num(yes, q4)
}
clogit <- function(p) qlogis(pmin(pmax(p, 0.005), 0.995))
jev_obs <- function(z, off, sdw) {  # mean over wordings of the clipped logit of a 2-decimal probability
  m <- sapply(off, function(o) clogit(round(plogis(z + o + rnorm(length(z), 0, sdw)), 2)))
  rowMeans(matrix(m, length(z)))
}
# The positive control's Jev parameters: the fit's Gaussian model with values near the above.
CTRL <- list(m1 = c(-1.5, 3.4, 3.4), m4 = c(-1.0, -1.0, 0), sp1 = 1.5, se1 = 0.3, sp4 = 0.6, se4 = 0.3)

population <- function(w, beta) {
  idx <- c(seq_len(N0), sample(ANTI, N_EXT[1], replace = TRUE), sample(CC, N_EXT[2], replace = TRUE))
  N <- length(idx)
  grp <- c(GRP0, rep(1L, N_EXT[1]), rep(2L, N_EXT[2]))
  x <- P$zunit_lensyn[idx]; gi <- as.integer(P$genre)[idx]; Fm <- Fm0[idx, , drop = FALSE]
  bg <- if (is.null(w$beta_grp)) c(beta, beta) else w$beta_grp
  u <- rnorm(max(as.integer(P$genre)), 0, 0.5)[gi]
  a <- uniroot(function(a) mean(plogis(a + bg[grp[1:N0]] * x[1:N0] + u[1:N0])) - 0.14, c(-15, 10))$root
  O <- rbinom(N, 1, 0.5)
  L <- rbinom(N, 1, plogis(a + bg[grp] * x + u))
  truth <- O == 1 & L == 1
  s <- ifelse(O == 0, 1L, ifelse(truth, 3L, 2L))
  RH <- matrix(0L, N, 3)
  for (k in 1:2) RH[1:N0, k] <- human(HUM[[k]], O[1:N0], truth[1:N0], N0)
  disputed <- RH[1:N0, 1] != RH[1:N0, 2]
  agreed <- which(!disputed)
  adj <- c(which(disputed), agreed[sample.int(length(agreed), min(17L, length(agreed)))])
  RH[adj, 3] <- human(ADJ, O[adj], truth[adj], length(adj))
  # The test pairs, their rewrites' balance.
  tp <- c(N0 + seq_len(N_TEST[1]), N0 + N_EXT[1] + seq_len(N_TEST[2]))
  J <- length(tp)
  ctl <- unlist(lapply(N_TEST, function(n) sample(rep(c(TRUE, FALSE), c(round(n / 3), n - round(n / 3))))))
  xr <- ifelse(ctl, x[tp] + rnorm(J, 0, 0.15), x[tp] - runif(J, 0.5, 1.5))
  dx <- xr - x[tp]; gt <- grp[tp]
  if (w$control) {
    c0 <- CTRL
    u1 <- rnorm(N, 0, c0$sp1); u4 <- rnorm(N, 0, c0$sp4)
    j1 <- c0$m1[s] + w$ko[grp] * x + u1 + rnorm(N, 0, c0$se1)
    j4 <- c0$m4[s] + w$kc[grp] * x + u4 + rnorm(N, 0, c0$se4)
    r1 <- c0$m1[s[tp]] + w$ko[gt] * x[tp] + w$kow[gt] * dx + REWRITE[["v1"]] + u1[tp] + rnorm(J, 0, c0$se1)
    r4 <- c0$m4[s[tp]] + w$kc[gt] * x[tp] + w$kcw[gt] * dx + REWRITE[["v4"]] + u4[tp] + rnorm(J, 0, c0$se4)
  } else {
    z1 <- JEV$a1[O + 1] + rnorm(N, 0, JEV$sd1) + w$ko[grp] * x
    fo <- if (w$opp_only) O else rep(1, N)
    z4 <- JEV$a4 + w$sep[grp] * truth + rnorm(N, 0, JEV$sd4) + fo * w$kc[grp] * x
    j1 <- jev_obs(z1, JEV$off1, JEV$sdw1); j4 <- jev_obs(z4, JEV$off4, JEV$sdw4)
    r1 <- jev_obs(z1[tp] + w$kow[gt] * dx + REWRITE[["v1"]], JEV$off1, JEV$sdw1)
    r4 <- jev_obs(z4[tp] + fo[tp] * w$kcw[gt] * dx + REWRITE[["v4"]], JEV$off4, JEV$sdw4)
  }
  list(N = N, x = x, g = gi, F = Fm, grp = grp, RH = RH, j1 = j1, j4 = j4, tp = tp, gt = gt, xr = xr,
       r1 = r1, r4 = r4, state = s, n_true = sum(truth[1:N0]))
}

DESIGNS <- list(D1 = list(n = N0, rw = 0), D2 = list(n = NA, rw = 0), D3 = list(n = NA, rw = 1), D4 = list(n = NA, rw = 2))

stan_data <- function(pop, design, slope_mode = 0L, delta = c(0, 0), beta_mode = 0L, sbeta_sd = 0.5) {
  ds <- DESIGNS[[design]]
  keep <- if (is.na(ds$n)) seq_len(pop$N) else seq_len(ds$n)
  use <- if (ds$rw == 0) integer(0) else which(pop$gt <= ds$rw)
  rw <- integer(length(keep)); rw[pop$tp[use]] <- seq_along(use)
  d <- list(N = length(keep), CH = 3, x = pop$x[keep], K = ncol(pop$F), F = pop$F[keep, , drop = FALSE],
       G = max(as.integer(P$genre)), g = pop$g[keep], grp = pop$grp[keep], RH = pop$RH[keep, , drop = FALSE],
       j1 = pop$j1[keep], j4 = pop$j4[keep], J = length(use), rw = rw, xr = as.array(pop$xr[use]),
       r1 = as.array(pop$r1[use]), r4 = as.array(pop$r4[use]),
       prior_b_sd = CF_PRIOR_B[["primary"]], prior_acc_sd = CF_PRIOR_ACC[["primary"]],
       mu_acc = unname(CF_PRIOR_MU[c("fa", "dsens", "fc", "dconv")]), kap_sd = 1,
       slope_mode = as.integer(slope_mode), delta1 = as.array(delta), delta4 = as.array(delta),
       beta_mode = as.integer(beta_mode), sbeta_sd = sbeta_sd)
  c(d, prepare_run_counts(pop, keep, use, N0))
}

model <- local({
  sm <- NULL
  function() { if (is.null(sm)) { rstan_options(auto_write = TRUE); sm <<- stan_model(file.path(here, "formtest_jev.stan")) }; sm }
})

init_fn <- function(d) function() {
  j <- function(n, c = 0) c + runif(n, -0.3, 0.3)
  a1 <- function(v) array(v, dim = length(v))
  l <- list(a0 = j(1), b0 = j(1), d0 = a1(j(d$K)), a1 = j(1, -1.8), beta = j(1), gam = a1(j(d$K)), tau = j(1, 0.5),
            zg = a1(j(d$G)), fa = a1(j(d$CH, d$mu_acc[1])), dsens = a1(j(d$CH, d$mu_acc[2])),
            fc = a1(j(d$CH, d$mu_acc[3])), dconv = a1(j(d$CH, d$mu_acc[4])),
            m1 = a1(j(3) + c(-1.5, 3, 3)), m4 = a1(j(3) + c(-1, -1, 0)), sd1 = j(1, 1.5), rho1 = j(1, 0.5),
            sd4 = j(1, 0.7), rho4 = j(1, 0.5), w1 = a1(j(2)), w4 = a1(j(2)), v1 = j(1), v4 = j(1))
  if (d$slope_mode == 1) { l$bf1 <- array(j(2), dim = c(1, 2)); l$bf4 <- array(j(2), dim = c(1, 2)) }
  if (d$beta_mode == 1) { l$sbeta <- array(j(1, 0.3), dim = 1); l$zb <- array(j(2), dim = c(1, 2)) }
  if (d$beta_mode == 2) l$bsep <- array(j(2), dim = c(1, 2))
  if (d$M > 0) {
    init_by_question <- function(centres) matrix(rep(centres, d$M) + j(2 * d$M), 2, d$M)
    l$run_base <- init_by_question(c(0, -5))
    l$run_separation <- init_by_question(c(2, 2))
    l$run_sd <- init_by_question(c(5, 5))
    l$run_shared_fraction <- runif(2, 0.65, 0.9)
  }
  l
}

fit_one <- function(d, seed) {
  t0 <- Sys.time()
  fit <- tryCatch(suppressWarnings(sampling(model(), data = d, chains = ST$chains, iter = ST$iter, cores = 1,
                                            refresh = 0, seed = seed, init = init_fn(d),
                                            control = list(adapt_delta = ST$adapt_delta))),
                  error = function(e) e)
  secs <- as.numeric(Sys.time() - t0, units = "secs")
  if (inherits(fit, "error")) return(data.frame(secs = secs, msg = conditionMessage(fit)))
  params <- c("beta_mean", "beta_g", "w1", "w4", "b4", "m4")
  if (d$M > 0) params <- c(params, "run_b", "run_w")
  ex <- rstan::extract(fit, pars = params)
  q <- function(v, nm) setNames(c(mean(v), sd(v), quantile(v, c(0.025, 0.25, 0.75, 0.975))),
                                paste0(nm, c("_est", "_sd", "_lo95", "_lo50", "_hi50", "_hi95")))
  s <- summary(fit)$summary
  s <- s[!grepl("^lp__", rownames(s)), , drop = FALSE]
  target_rows <- grepl("^(beta_mean|beta_g\\[|[bw][14]\\[|run_[bw]\\[)", rownames(s))
  sampling_depth <- vapply(get_sampler_params(fit, inc_warmup = FALSE),
                          function(chain) sum(chain[, "treedepth__"] >= 10), 0L)
  run_fit <- numeric(0)
  if (d$M > 0) {
    for (m in seq_len(d$M)) for (g in 1:2) for (question in 1:2) {
      for (slope in c("b", "w")) {
        param <- ex[[paste0("run_", slope)]]
        name <- paste0("run_", slope, c("1", "4")[question], "_g", g, "_m", m)
        run_fit <- c(run_fit, q(param[, question, g, m], name))
      }
    }
  }
  data.frame(as.list(c(q(ex$beta_mean, "beta"), q(ex$beta_g[, 1], "betaA"), q(ex$beta_g[, 2], "betaC"), q(ex$w4[, 1], "w4a"), q(ex$w4[, 2], "w4c"), q(ex$b4[, 1], "b4a"),
                       q(ex$b4[, 2], "b4c"), q(ex$w1[, 1], "w1a"), sep_est = median(ex$m4[, 3] - ex$m4[, 2]), run_fit)),
             rhat = max(s[, "Rhat"], na.rm = TRUE), rhat_par = rownames(s)[which.max(s[, "Rhat"])],
             rhat_target = max(s[target_rows, "Rhat"], na.rm = TRUE),
             min_ess_target = min(s[target_rows, "n_eff"], na.rm = TRUE),
             ndiv = rstan::get_num_divergent(fit), maxdepth_hits = sum(sampling_depth),
             secs = secs, msg = "", stringsAsFactors = FALSE)
}

# A cell: world, beta, designs, and fit modes ("eq"; "free"; "dep-0.2" etc.: b = w + delta).
cell <- function(world, beta, designs = names(DESIGNS), modes = "eq", draws = 50)
  data.frame(world = world, beta = beta, designs = paste(designs, collapse = ","), modes = paste(modes, collapse = ","),
             draws = draws, stringsAsFactors = FALSE)
# beta is partially pooled by relation group in every fit ("pool" modes; Brett: "partially
# pooled"), except one D1 fit with a shared beta, the registered estimand on the 200.
STAGES <- list(
  control = rbind(cell("P0", 0, "D1", "eq"), cell("P0", 0, modes = "eqpool"),
                  cell("P0", 0.75, "D1", "eq"), cell("P0", 0.75, modes = "eqpool")),
  main = rbind(cell("J0", 0, modes = "eqpool"), cell("J0", 0.75, modes = "eqpool"),
               cell("J1", 0, modes = "eqpool"), cell("J1", 0.75, modes = "eqpool")),
  mismatch = rbind(cell("J2", 0, c("D1", "D2", "D4"), "eqpool"), cell("J3", 0, c("D1", "D2", "D4"), "eqpool"),
                   cell("J4", 0, c("D1", "D2", "D4"), "eqpool"), cell("J5", 0, c("D1", "D2", "D4"), "eqpool"),
                   cell("J6", 0, c("D1", "D2", "D4"), "eqpool"),
                   cell("J1weak", 0, c("D1", "D2", "D4"), "eqpool"), cell("J1strong", 0, c("D1", "D2", "D4"), "eqpool")),
  transport = rbind(cell("J1", 0, c("D2", "D4"), c("freepool", "dep-0.2pool", "dep0.2pool")),
                    cell("J4", 0, c("D4"), c("freepool", "dep-0.2pool", "dep0.2pool"))),
  # How much the pooling prior decides: complete, none, and partial at three prior SDs, in a
  # world where beta is the same in both groups (J1) and one where it differs (J5).
  pooling = rbind(cell("J1", 0, c("D1", "D2", "D4"), c("eq", "eqsep", "eqpool0.25", "eqpool", "eqpool1")),
                  cell("J5", 0, c("D1", "D2", "D4"), c("eq", "eqsep", "eqpool0.25", "eqpool", "eqpool1"))),
  run_counts_control = rbind(cell("P0", 0, c("D1", "D2", "D4"), "eqpool", draws = 20),
                             cell("P0", 0.75, c("D1", "D2", "D4"), "eqpool", draws = 20)))

fit_grid <- function(stage, ci, draw) {
  cl <- STAGES[[stage]][ci, ]
  design <- strsplit(cl$designs, ",", fixed = TRUE)[[1]]
  mode <- strsplit(cl$modes, ",", fixed = TRUE)[[1]]
  seed <- 20261130L + 7919L * match(cl$world, names(WORLDS)) + 101L * round(100 * cl$beta) + as.integer(draw)
  data.frame(stage = stage, world = cl$world, beta = cl$beta, design = rep(design, each = length(mode)),
             mode = rep(mode, times = length(design)), draw = draw, seed = seed)
}

one_job <- function(grid) {
  seed <- grid$seed[1]
  set.seed(seed)
  pop <- population(WORLDS[[grid$world[1]]], grid$beta[1])
  if (grid$stage[1] == "run_counts_control") pop$run_counts <- simulate_run_counts(pop, N0)
  rows <- lapply(seq_len(nrow(grid)), function(i) {
    dn <- grid$design[i]
    md <- grid$mode[i]
    # Mode names: eq | free | dep<delta>, then the beta pooling: "" shared; "sep" none;
    # "pool" partial with sbeta_sd 0.5; "pool<sd>" partial with that sbeta_sd.
    bm <- if (grepl("pool", md)) 1L else if (grepl("sep", md)) 2L else 0L
    ssd <- if (grepl("pool[0-9]", md)) as.numeric(sub(".*pool", "", md)) else 0.5
    mb <- sub("(pool[0-9.]*|sep)$", "", md)
    sm <- if (mb == "eq") 0L else if (mb == "free") 1L else 2L
    dl <- if (sm == 2L) as.numeric(sub("dep", "", mb)) else 0
    r <- tryCatch(fit_one(stan_data(pop, dn, sm, c(dl, dl), bm, ssd), seed),
                  error = function(e) data.frame(msg = conditionMessage(e)))
    cbind(grid[i, ], n_true = pop$n_true, r)
  })
  bind_fit_rows(rows)
}

bind_fit_rows <- function(rows) {
  cols <- unique(c(names(rows[[1]]), "beta_est", unlist(lapply(rows, names))))
  do.call(rbind, lapply(rows, function(x) {
    x[setdiff(cols, names(x))] <- NA
    x[cols]
  }))
}

if (MODE == "time") {
  invisible(model())
  set.seed(1)
  pop <- population(WORLDS$J1, 0)
  for (dn in names(DESIGNS)) {
    r <- fit_one(stan_data(pop, dn), 1)
    cat(dn, "N", stan_data(pop, dn)$N, "J", stan_data(pop, dn)$J, "secs", round(r$secs), "beta", round(r$beta_est, 2),
        "sd", round(r$beta_sd, 2), "w4a", round(r$w4a_est, 2), "w4c", round(r$w4c_est, 2), "sep", round(r$sep_est, 2),
        "rhat", round(r$rhat, 3), r$rhat_par, "ndiv", r$ndiv, r$msg, "\n")
  }
  quit(save = "no")
}

if (MODE == "check") {
  set.seed(17)
  N_EXT <- c(20L, 20L)
  N_TEST <- c(10L, 10L)
  pop <- population(WORLDS$P0, 0)
  pop$run_counts <- simulate_run_counts(pop, N0)
  ST$iter <- 600
  panel <- stan_data(pop, "D4", beta_mode = 1L)
  stopifnot(panel$M == 2L, panel$RP == N0 + sum(N_TEST), panel$J == sum(N_TEST))
  stopifnot(sum(panel$run_counts[, 1, , 1]) == 3L * N0 + 20L * sum(N_TEST))
  baseline <- stan_data(pop, "D1", beta_mode = 1L)
  stopifnot(baseline$RP == N0, baseline$J == 0L)
  pop$run_counts <- NULL
  no_panel <- stan_data(pop, "D1", beta_mode = 1L)
  for (d in list(no_panel, baseline, panel)) {
    f <- fit_one(d, 17)
    if (nzchar(f$msg)) stop(f$msg)
    print(f[, c("beta_est", "w4a_est", "rhat", "rhat_par", "rhat_target",
                "min_ess_target", "ndiv", "maxdepth_hits", "secs")])
  }
  quit(save = "no")
}

if (MODE == "run") {
  stopifnot(length(args) >= 2L, args[2] %in% names(STAGES), !is.na(CORES), CORES >= 1L)
  stage <- args[2]
  g <- STAGES[[stage]]
  if (length(args) >= 3L) g$draws <- as.integer(args[3])
  stopifnot(all(!is.na(g$draws) & g$draws >= 1L))
  out_dir <- if (length(args) >= 4L) args[4] else file.path(here, "results")
  dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)
  f <- file.path(out_dir, sprintf("formtest_jev_%s_draws.tsv", stage))
  if (file.exists(f)) stop("Output already exists: ", f)
  jobs <- do.call(rbind, lapply(seq_len(nrow(g)), function(i) data.frame(ci = i, draw = seq_len(g$draws[i]))))
  grids <- Map(function(ci, draw) fit_grid(stage, ci, draw), jobs$ci, jobs$draw)
  invisible(model())
  t0 <- Sys.time()
  res <- mclapply(grids, function(grid) {
    rows <- tryCatch(one_job(grid), error = function(e) cbind(grid, msg = conditionMessage(e)))
    cat(sprintf("%s %s beta=%s %s draw=%s: %s/%s fits returned\n", stage, grid$world[1],
                grid$beta[1], paste(unique(grid$mode), collapse = ","), grid$draw[1],
                sum(!is.na(rows$beta_est)), nrow(grid)))
    rows
  }, mc.cores = min(CORES, nrow(jobs)), mc.preschedule = FALSE)
  for (i in seq_along(res)) {
    if (!is.data.frame(res[[i]])) {
      msg <- if (is.null(res[[i]])) "Worker exited without returning a result" else as.character(res[[i]])
      res[[i]] <- cbind(grids[[i]], msg = msg)
    }
  }
  d <- bind_fit_rows(res)
  tmp <- tempfile(tmpdir = out_dir)
  write.table(d, tmp, sep = "\t", row.names = FALSE, quote = TRUE)
  stopifnot(file.rename(tmp, f))
  cat(nrow(d), "rows from", nrow(jobs), "jobs in", format(Sys.time() - t0), "->", f, "\n")
}
