# Follow-up fake data for the expert form experiment (README.md, "Next"), 2026-11-28.
#   A. Part 1 with extraction bias: the extracted pair's apparent antonymy rises by eta per SD of
#      balance (whoever extracts reads the passage). glmer, 400 draws per cell.
#   B. Part 2 with a measured naturalness covariate: a blind rating of each version (noisy, SD 0.5)
#      that tracks the awkwardness of balance-lowering rewrites; fitted with and without it.
#   C. A Bayesian check (brms) on the cells where glmer's standard errors looked wrong (Part 1, two
#      raters) and on Part 2 at the enriched rate. Priors: coefficients normal(0, 1), intercept
#      student_t(3, 0, 2.5), item SD half-normal(0, 2.5) (wider than the registered genre-SD prior,
#      because item spread here is large by construction). 100 draws per cell.
# Usage: Rscript analysis/fake-data-2026-11-28-experts/sim_experts2.R [cores]
suppressPackageStartupMessages({ library(lme4); library(parallel); library(brms) })
args <- commandArgs(trailingOnly = TRUE)
CORES <- if (length(args) >= 1) as.integer(args[1]) else 8
here <- "analysis/fake-data-2026-11-28-experts"
source_lines <- readLines(file.path(here, "sim_experts.R"))
# reuse the data setup and helpers from sim_experts.R (everything before the "run" section)
cut <- grep("^# -+ run$", source_lines)
eval(parse(text = source_lines[seq_len(cut - 1)]))

# ---------------------------------------------------------------- A. extraction bias
part1_eta <- function(beta, eta, none_mode, n_rater, sd = 2.2, base = 0.15, seed, fit = "glmer") {
  set.seed(seed)
  a <- alpha_for(base, sd, X1, beta)
  n <- length(X1)
  theta <- a + beta * X1 + sd * rnorm(n) + eta * X1          # apparent antonymy of the extracted pair
  ztheta <- (theta - mean(theta)) / sd(theta)
  none <- runif(n) < plogis(qlogis(0.10) - 1.0 * ztheta)
  delta <- rnorm(n_rater, 0, 0.4)
  d <- expand.grid(item = seq_len(n), rater = seq_len(n_rater))
  d$x <- X1[d$item]
  d$y <- rbinom(nrow(d), 1, plogis(theta[d$item] - delta[d$rater]))
  if (none_mode == "exclude") d <- d[!none[d$item], ] else d$y[none[d$item]] <- 0
  d$rater <- factor(d$rater); d$item <- factor(d$item)
  if (fit == "brms") return(fit_brms(d, y ~ x + rater + (1 | item), "b_x"))
  c(fit_coef(y ~ x + rater + (1 | item), d, "x"), share_opp = mean(d$y))
}

# ---------------------------------------------------------------- B. naturalness covariate
part2_nat <- function(gamma, J, confound, with_nat, base = 0.35, seed, lambda = -0.2, fit = "glmer") {
  set.seed(seed)
  sd <- if (base == 0.15) 2.2 else 1.2
  xorig <- sample(z, J, replace = TRUE)
  a <- alpha_for(base, sd, xorig, 0)
  theta <- a + sd * rnorm(J)
  delta <- c(0.2, -0.2) + rnorm(2, 0, 0.2)
  k <- sample(rep(c("WC", "OW", "OC"), times = c(round(2 * J / 3), round(J / 6), J - round(2 * J / 3) - round(J / 6))))
  flip <- sample(rep(c(FALSE, TRUE), length.out = J))
  v1 <- substr(k, 1, 1); v2 <- substr(k, 2, 2)
  ver <- rbind(ifelse(flip, v2, v1), ifelse(flip, v1, v2))
  dW <- rnorm(J, -1.2, 0.3); dC <- rnorm(J, 0, 0.1)
  awkW <- pmax(0, -dW + rnorm(J, 0, 0.4)); awkC <- pmax(0, rnorm(J, 0.2, 0.2))   # rewrites vary in awkwardness
  d <- do.call(rbind, lapply(1:2, function(r) data.frame(item = seq_len(J), rater = r, v = ver[r, ])))
  d$dbal <- ifelse(d$v == "W", dW[d$item], ifelse(d$v == "C", dC[d$item], 0))
  d$rewritten <- as.integer(d$v != "O")
  awk <- ifelse(d$v == "W", awkW[d$item], ifelse(d$v == "C", awkC[d$item], 0))
  d$nat <- -(awk + rnorm(nrow(d), 0, 0.5))                   # blind naturalness rating, noisy
  eta <- theta[d$item] - delta[d$rater] + gamma * d$dbal + lambda * d$rewritten + confound * awk
  d$y <- rbinom(nrow(d), 1, plogis(eta))
  d$rater <- factor(d$rater); d$item <- factor(d$item)
  f <- if (with_nat) y ~ dbal + rewritten + nat + rater + (1 | item) else y ~ dbal + rewritten + rater + (1 | item)
  if (fit == "brms") return(fit_brms(d, f, "b_dbal"))
  c(fit_coef(f, d, "dbal"), share_opp = mean(d$y))
}

# ---------------------------------------------------------------- C. brms
PRI <- c(set_prior("student_t(3, 0, 2.5)", class = "Intercept"), set_prior("normal(0, 1)", class = "b"),
         set_prior("normal(0, 2.5)", class = "sd"))
TMPL <- list()
fit_brms <- function(d, f, par) {
  key <- paste(deparse(f), collapse = "")
  if (is.null(TMPL[[key]])) {
    TMPL[[key]] <<- suppressWarnings(suppressMessages(brm(f, data = d, family = bernoulli(), prior = PRI, chains = 1,
                                     iter = 300, refresh = 0, silent = 2, backend = "rstan", seed = 1)))
  }
  m <- tryCatch(suppressWarnings(suppressMessages(update(TMPL[[key]], newdata = d, recompile = FALSE, chains = 4,
                iter = 1000, cores = 1, refresh = 0, silent = 2, seed = 7, control = list(adapt_delta = 0.95)))),
                error = function(e) NULL)
  if (is.null(m)) return(c(est = NA, se = NA, lo = NA, hi = NA, rhat = NA, share_opp = mean(d$y)))
  dr <- as_draws_df(m, variable = par)[[par]]
  c(est = mean(dr), se = sd(dr), lo = unname(quantile(dr, 0.025)), hi = unname(quantile(dr, 0.975)),
    rhat = max(brms::rhat(m), na.rm = TRUE), share_opp = mean(d$y))
}

# one task per (setting, draw), so every core is busy whatever the number of settings
run_grid <- function(g, fun, draws, offset, extra = list()) {
  tasks <- expand.grid(i = seq_len(nrow(g)), dr = seq_len(draws))
  do.call(rbind, mclapply(seq_len(nrow(tasks)), function(k) {
    i <- tasks$i[k]; dr <- tasks$dr[k]; row <- g[i, , drop = FALSE]
    r <- do.call(fun, c(as.list(row), extra, seed = offset + 1000 * i + dr))
    data.frame(row, draw = dr, t(r), stringsAsFactors = FALSE)
  }, mc.cores = CORES, mc.preschedule = TRUE))
}
t0 <- Sys.time()
gA <- expand.grid(beta = c(0, 0.5), eta = c(0, 0.3, 0.6), none_mode = c("exclude", "context"), n_rater = c(2, 4),
                  stringsAsFactors = FALSE)
A <- run_grid(gA, part1_eta, 400, 3e6)
gB <- expand.grid(gamma = c(0, 0.6), J = c(150, 250), confound = c(0, -0.2), with_nat = c(FALSE, TRUE),
                  stringsAsFactors = FALSE)
B <- run_grid(gB, part2_nat, 400, 4e6)
write.table(A, file.path(here, "results", "extraction_draws.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
write.table(B, file.path(here, "results", "naturalness_draws.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
cat(sprintf("A and B: %.1f min\n", as.numeric(difftime(Sys.time(), t0, units = "mins"))))

gC1 <- expand.grid(beta = c(0, 0.5), eta = 0, none_mode = "exclude", n_rater = 2, stringsAsFactors = FALSE)
gC2 <- expand.grid(gamma = c(0, 0.6), J = 150, confound = 0, with_nat = FALSE, stringsAsFactors = FALSE)
C1 <- run_grid(gC1, part1_eta, 100, 5e6, list(fit = "brms"))
C2 <- run_grid(gC2, part2_nat, 100, 6e6, list(fit = "brms"))
write.table(C1, file.path(here, "results", "brms_part1_draws.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
write.table(C2, file.path(here, "results", "brms_part2_draws.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)

summ2 <- function(d, truth, keys) {
  s <- split(d, d[keys], drop = TRUE)
  do.call(rbind, lapply(s, function(x) {
    ok <- is.finite(x$est) & is.finite(x$se); tr <- x[[truth]][1]
    zz <- (x$est[ok] - tr) / x$se[ok]
    hit <- if ("lo" %in% names(x)) x$lo[ok] <= tr & x$hi[ok] >= tr else abs(zz) <= 1.96
    above <- if ("lo" %in% names(x)) x$lo[ok] > 0 else x$est[ok] - 1.96 * x$se[ok] > 0
    data.frame(x[1, keys, drop = FALSE], draws = nrow(x), failed = sum(!ok), mean_est = round(mean(x$est[ok]), 3),
               bias = round(mean(x$est[ok]) - tr, 3), sd_est = round(sd(x$est[ok]), 3), mean_se = round(mean(x$se[ok]), 3),
               z_sd = round(sd(zz), 2), cover95 = round(mean(hit), 3), cover95_mcse = round(sqrt(mean(hit) * (1 - mean(hit)) / sum(ok)), 3),
               above0 = round(mean(above), 3),
               max_rhat = if ("rhat" %in% names(x)) round(max(x$rhat, na.rm = TRUE), 3) else NA)
  }))
}
sA <- summ2(A, "beta", c("beta", "eta", "none_mode", "n_rater"))
sB <- summ2(B, "gamma", c("gamma", "J", "confound", "with_nat"))
sC1 <- summ2(C1, "beta", c("beta", "n_rater"))
sC2 <- summ2(C2, "gamma", c("gamma", "J"))
for (nm in c("sA", "sB", "sC1", "sC2"))
  write.table(get(nm), file.path(here, "results", paste0(nm, "_summary.tsv")), sep = "\t", row.names = FALSE, quote = FALSE)
options(width = 200)
cat("\nA. extraction bias\n"); print(sA[order(sA$n_rater, sA$none_mode, sA$beta, sA$eta), ], row.names = FALSE)
cat("\nB. naturalness covariate (base 0.35)\n"); print(sB[order(sB$with_nat, sB$confound, sB$J, sB$gamma), ], row.names = FALSE)
cat("\nC1. brms, Part 1, two raters\n"); print(sC1, row.names = FALSE)
cat("\nC2. brms, Part 2, J = 150, base 0.35\n"); print(sC2, row.names = FALSE)
cat(sprintf("\nTotal %.1f min\n", as.numeric(difftime(Sys.time(), t0, units = "mins"))))
