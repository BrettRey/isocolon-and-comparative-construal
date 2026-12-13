# Fake-data check (b): how precisely do 1-4 coding batches recover a planted link between
# balance and the opposition type (canonical antonyms vs opposition built by the text)?
#
# Pool: the 318 antithesis pairs not used in calibration, with their real balance scores
# and genres (cache/aa_pool.tsv). The opposition type is simulated. Each batch of 50 items
# holds about 32-33 antithesis pairs, drawn in a fixed random order stratified by balance
# quintile. Two coders with stated error rates; disagreements go to an adjudicator.
# Model: glmer(code ~ balance_z + (1 | genre)); the population share of canonical pairs is
# poststratified over all 358 antithesis pairs.

suppressPackageStartupMessages({ library(lme4); library(parallel) })

args <- commandArgs(trailingOnly = TRUE)
R <- if (length(args)) as.integer(args[1]) else 200
set.seed(20261022)

pool_all <- read.delim("cache/aa_pool.tsv")
pool_all$bz <- as.numeric(scale(pool_all$balance))
pool <- subset(pool_all, calibration == 0)
pool$q <- cut(pool$balance, quantile(pool$balance, 0:5 / 5), include.lowest = TRUE, labels = FALSE)
sizes <- c(33, 65, 98, 130)  # antithesis items in 1, 2, 3, 4 batches of 50

coders <- list(good = c(sens = 0.90, spec = 0.90), weaker = c(sens = 0.80, spec = 0.85))
adjudicator_accuracy <- 0.80
genre_sd <- 0.5

draw_order <- function() {
  by_q <- lapply(split(seq_len(nrow(pool)), pool$q), function(i) i[sample.int(length(i))])
  m <- max(lengths(by_q))
  ord <- unlist(lapply(seq_len(m), function(k) unlist(lapply(by_q, function(v) if (k <= length(v)) v[k]))))
  ord
}

code <- function(truth, q) {
  ifelse(truth == 1, rbinom(length(truth), 1, q["sens"]), rbinom(length(truth), 1, 1 - q["spec"]))
}

fit <- function(y, d) {
  m <- tryCatch(suppressMessages(glmer(y ~ bz + (1 | genre), data = d, family = binomial,
                                       control = glmerControl(calc.derivs = FALSE))),
                error = function(e) NULL)
  if (is.null(m)) return(c(b = NA, se = NA, share = NA, singular = NA))
  share <- mean(predict(m, newdata = pool_all, type = "response", allow.new.levels = TRUE))
  c(b = unname(fixef(m)["bz"]), se = sqrt(as.matrix(vcov(m))[2, 2]),
    share = share, singular = as.numeric(isSingular(m)))
}

one_rep <- function(rep, p0, beta, coder) {
  genres <- unique(pool_all$genre)
  u <- setNames(rnorm(length(genres), 0, genre_sd), genres)
  eta0 <- beta * pool_all$bz + u[pool_all$genre]
  a <- uniroot(function(a) mean(plogis(a + eta0)) - p0, c(-15, 15))$root
  truth_all <- rbinom(nrow(pool_all), 1, plogis(a + eta0))
  share_true <- mean(truth_all)
  truth <- truth_all[pool_all$calibration == 0]
  ord <- draw_order()
  q <- coders[[coder]]
  c1 <- code(truth, q); c2 <- code(truth, q)
  adj <- ifelse(c1 == c2, c1, ifelse(runif(length(truth)) < adjudicator_accuracy, truth, 1 - truth))
  out <- list()
  for (n in sizes) {
    idx <- ord[seq_len(n)]
    d <- pool[idx, ]
    for (arm in c("adjudicated", "oracle")) {
      y <- if (arm == "adjudicated") adj[idx] else truth[idx]
      f <- if (length(unique(y)) < 2) c(b = NA, se = NA, share = NA, singular = NA) else fit(y, d)
      out[[length(out) + 1]] <- data.frame(rep = rep, p0 = p0, beta = beta, coder = coder, n = n,
                                           arm = arm, b = f["b"], se = f["se"], share = f["share"],
                                           share_true = share_true, singular = f["singular"],
                                           agree = mean(c1[idx] == c2[idx]))
    }
  }
  do.call(rbind, out)
}

grid <- expand.grid(p0 = c(0.2, 0.4), beta = c(0, 0.5, 1.0), coder = names(coders), stringsAsFactors = FALSE)
t0 <- Sys.time()
res <- do.call(rbind, lapply(seq_len(nrow(grid)), function(g) {
  do.call(rbind, mclapply(seq_len(R), function(r) one_rep(r, grid$p0[g], grid$beta[g], grid$coder[g]),
                          mc.cores = 10, mc.set.seed = TRUE))
}))
dir.create("results", showWarnings = FALSE)
write.table(res, "results/coding_draws.tsv", sep = "\t", row.names = FALSE, quote = FALSE)

ok <- !is.na(res$b)
res$z <- res$b / res$se
summ <- do.call(rbind, lapply(split(res, list(res$p0, res$beta, res$coder, res$n, res$arm), drop = TRUE), function(x) {
  v <- !is.na(x$b)
  data.frame(p0 = x$p0[1], beta = x$beta[1], coder = x$coder[1], n_antithesis = x$n[1], arm = x$arm[1],
             fits = sum(v), mean_b = mean(x$b[v]), sd_b = sd(x$b[v]),
             ci_halfwidth = mean(1.96 * x$se[v]),
             power_or_fpr = mean(abs(x$z[v]) > 1.96),
             coverage = mean(abs(x$b[v] - x$beta[1]) <= 1.96 * x$se[v]),
             share_bias = mean(x$share[v] - x$share_true[v]),
             share_rmse = sqrt(mean((x$share[v] - x$share_true[v])^2)),
             singular = mean(x$singular[v]), coder_agreement = mean(x$agree))
}))
summ <- summ[order(summ$arm, summ$coder, summ$p0, summ$beta, summ$n_antithesis), ]
write.table(summ, "results/coding_summary.tsv", sep = "\t", row.names = FALSE, quote = FALSE)
cat(sprintf("replicates per cell: %d; elapsed: %.1f min\n", R, as.numeric(difftime(Sys.time(), t0, units = "mins"))))
print(format(summ, digits = 3), row.names = FALSE)
