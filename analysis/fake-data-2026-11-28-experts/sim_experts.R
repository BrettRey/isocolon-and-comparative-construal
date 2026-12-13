# Fake data for the expert form experiment (EXPERT-FORM-EXPERIMENT.md, restructured 2026-11-28).
# Brett: "let's run it with fake data first". No expert judgment exists yet; everything below is
# simulated. Real inputs: the whole-unit balance scores of the 200 pairs (standardized as in the
# registered run) and which of them either coder marked as an opposition (131).
#
# Part 1 (writer question): experts judge the terms alone for every opposition passage; the
# passage's latent antonymy theta_i = alpha + beta * x_i + sd * e_i, where x_i is the original
# balance. Balance can't reach a terms-alone judgment, so the generator has no form term. Some
# passages yield no short pair ("none"); they're either dropped or counted as "only in context".
# Fit: 1PL IRT with a latent regression, i.e. glmer(y ~ x + rater + (1 | item), binomial).
#
# Part 2 (reader question): experts judge items in the passage as written (O), rewritten to lower
# balance (W), or with a control rewrite (C), crossed so no expert sees an item twice: 2/3 of
# items W/C, 1/6 O/W, 1/6 O/C, versions counterbalanced between the two experts.
# logit P(opposites) = theta_i - delta_r + gamma * dbal + lambda * rewritten + psi * awkward,
# where dbal is the version's balance change (SD units) and awkward grows with the size of a W
# rewrite (the naturalness confound the reviewers raised). Fit: glmer(y ~ dbal + rewritten +
# rater + (1 | item)), gamma = coefficient on dbal.
#
# glmer is a fast stand-in for sizing, as glm was in stage 2; a Bayesian check on a subset can
# follow. Usage: Rscript analysis/fake-data-2026-11-28-experts/sim_experts.R [draws] [cores]
suppressPackageStartupMessages({ library(lme4); library(parallel) })
args <- commandArgs(trailingOnly = TRUE)
DRAWS <- if (length(args) >= 1) as.integer(args[1]) else 200
CORES <- if (length(args) >= 2) as.integer(args[2]) else 8
here <- "analysis/fake-data-2026-11-28-experts"
run <- "analysis/coded-sample-2026-11-26/run-2026-11-28"
dir.create(file.path(here, "results"), showWarnings = FALSE)

pairs <- read.delim(file.path(run, "pairs.tsv"), stringsAsFactors = FALSE)
codes <- read.delim(file.path(run, "codes.tsv"), stringsAsFactors = FALSE, colClasses = "character", na.strings = character(0))
z <- as.numeric(scale(pairs$unit_composite))
names(z) <- pairs$item_id
opp_ids <- sort(unique(codes$item_id[codes$opposition == "yes"]))
X1 <- unname(z[opp_ids])                      # Part 1: real balance of the 131 opposition passages
stopifnot(length(X1) == 131)

# alpha giving a target marginal share of "opposites" for a given sd and x distribution
alpha_for <- function(base, sd, x, beta) {
  f <- function(a) mean(sapply(x, function(xi) mean(plogis(a + beta * xi + sd * qnorm(ppoints(50)))))) - base
  uniroot(f, c(-10, 5))$root
}

fit_coef <- function(formula, d, term) {
  m <- tryCatch(suppressWarnings(suppressMessages(glmer(formula, data = d, family = binomial,
                 control = glmerControl(calc.derivs = FALSE)))), error = function(e) NULL)
  if (is.null(m)) return(c(est = NA, se = NA, sing = NA))
  co <- summary(m)$coefficients
  if (!term %in% rownames(co)) return(c(est = NA, se = NA, sing = NA))
  c(est = co[term, 1], se = co[term, 2], sing = as.numeric(isSingular(m)))
}

# ---------------------------------------------------------------- Part 1
part1_one <- function(beta, none_mode, select, n_rater, sd = 2.2, base = 0.15, seed) {
  set.seed(seed)
  a <- alpha_for(base, sd, X1, beta)
  n <- length(X1)
  theta <- a + beta * X1 + sd * rnorm(n)
  ztheta <- (theta - mean(theta)) / sd(theta)
  # passages with no short pair: about 30% of the 131 before careful extraction, 10% after;
  # fewer where antonymy is strong; with select = TRUE, also more often at higher balance
  pn <- plogis(qlogis(0.10) - 1.0 * ztheta + if (select) 0.8 * X1 else 0)
  none <- runif(n) < pn
  delta <- rnorm(n_rater, 0, 0.4)
  d <- expand.grid(item = seq_len(n), rater = seq_len(n_rater))
  d$x <- X1[d$item]
  d$y <- rbinom(nrow(d), 1, plogis(theta[d$item] - delta[d$rater]))
  if (none_mode == "exclude") d <- d[!none[d$item], ] else d$y[none[d$item]] <- 0
  d$rater <- factor(d$rater); d$item <- factor(d$item)
  r <- fit_coef(y ~ x + rater + (1 | item), d, "x")
  c(r, n_items = length(unique(d$item)), share_opp = mean(d$y))
}

# ---------------------------------------------------------------- Part 2
part2_one <- function(gamma, J, base, confound, seed, lambda = -0.2) {
  set.seed(seed)
  sd <- if (base == 0.15) 2.2 else 1.2
  xorig <- sample(z, J, replace = TRUE)
  a <- alpha_for(base, sd, xorig, 0)
  theta <- a + sd * rnorm(J)
  delta <- c(0.2, -0.2) + rnorm(2, 0, 0.2)
  # allocation: 2/3 W/C, 1/6 O/W, 1/6 O/C; counterbalanced between the two experts
  k <- sample(rep(c("WC", "OW", "OC"), times = c(round(2 * J / 3), round(J / 6), J - round(2 * J / 3) - round(J / 6))))
  flip <- sample(rep(c(FALSE, TRUE), length.out = J))
  v1 <- substr(k, 1, 1); v2 <- substr(k, 2, 2)
  ver <- rbind(ifelse(flip, v2, v1), ifelse(flip, v1, v2))     # rows: expert 1, expert 2
  dW <- rnorm(J, -1.2, 0.3); dC <- rnorm(J, 0, 0.1)
  d <- do.call(rbind, lapply(1:2, function(r) data.frame(item = seq_len(J), rater = r, v = ver[r, ])))
  d$dbal <- ifelse(d$v == "W", dW[d$item], ifelse(d$v == "C", dC[d$item], 0))
  d$rewritten <- as.integer(d$v != "O")
  awkward <- ifelse(d$v == "W", -d$dbal, 0)                    # grows with the size of a W rewrite
  eta <- theta[d$item] - delta[d$rater] + gamma * d$dbal + lambda * d$rewritten + confound * awkward
  d$y <- rbinom(nrow(d), 1, plogis(eta))
  d$rater <- factor(d$rater); d$item <- factor(d$item)
  r <- fit_coef(y ~ dbal + rewritten + rater + (1 | item), d, "dbal")
  c(r, n_judgments = nrow(d), share_opp = mean(d$y))
}

# ---------------------------------------------------------------- run
g1 <- expand.grid(beta = c(0, 0.5, 1), none_mode = c("exclude", "context"), select = c(FALSE, TRUE),
                  n_rater = c(2, 4), stringsAsFactors = FALSE)
g2 <- expand.grid(gamma = c(0, 0.6), J = c(100, 150, 250), base = c(0.15, 0.35), confound = c(0, -0.2),
                  stringsAsFactors = FALSE)
job <- function(i, g, fun, offset) {
  row <- g[i, ]
  out <- lapply(seq_len(DRAWS), function(dr) {
    r <- do.call(fun, c(as.list(row), seed = offset + 1000 * i + dr))
    data.frame(row, draw = dr, t(r), stringsAsFactors = FALSE)
  })
  do.call(rbind, out)
}
t0 <- Sys.time()
p1 <- do.call(rbind, mclapply(seq_len(nrow(g1)), job, g = g1, fun = part1_one, offset = 1e6, mc.cores = CORES))
write.table(p1, file.path(here, "results", "part1_draws.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
p2 <- do.call(rbind, mclapply(seq_len(nrow(g2)), job, g = g2, fun = part2_one, offset = 2e6, mc.cores = CORES))
write.table(p2, file.path(here, "results", "part2_draws.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)

summ <- function(d, truth_col, keys) {
  s <- split(d, d[keys], drop = TRUE)
  do.call(rbind, lapply(s, function(x) {
    ok <- is.finite(x$est) & is.finite(x$se)
    tr <- x[[truth_col]][1]
    zz <- (x$est[ok] - tr) / x$se[ok]
    cov95 <- mean(abs(zz) <= 1.96)
    data.frame(x[1, keys, drop = FALSE], draws = nrow(x), failed = sum(!ok), singular = sum(x$sing[ok] == 1),
               mean_est = round(mean(x$est[ok]), 3), bias = round(mean(x$est[ok]) - tr, 3),
               sd_est = round(sd(x$est[ok]), 3), mean_se = round(mean(x$se[ok]), 3),
               z_mean = round(mean(zz), 2), z_sd = round(sd(zz), 2),
               cover95 = round(cov95, 3), cover95_mcse = round(sqrt(cov95 * (1 - cov95) / sum(ok)), 3),
               excl0_pos = round(mean(x$est[ok] - 1.96 * x$se[ok] > 0), 3),
               mean_share_opp = round(mean(x$share_opp), 3))
  }))
}
s1 <- summ(p1, "beta", c("beta", "none_mode", "select", "n_rater"))
s2 <- summ(p2, "gamma", c("gamma", "J", "base", "confound"))
s1 <- s1[do.call(order, s1[c("n_rater", "select", "none_mode", "beta")]), ]
s2 <- s2[do.call(order, s2[c("base", "confound", "J", "gamma")]), ]
write.table(s1, file.path(here, "results", "part1_summary.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
write.table(s2, file.path(here, "results", "part2_summary.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
options(width = 220)
cat("Part 1\n"); print(s1, row.names = FALSE)
cat("\nPart 2\n"); print(s2, row.names = FALSE)
cat(sprintf("\n%d draws per cell; %.1f min\n", DRAWS, as.numeric(difftime(Sys.time(), t0, units = "mins"))))
