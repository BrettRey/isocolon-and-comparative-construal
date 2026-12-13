# Fake-data check for the v4 prediction (abstract v4, DECISIONS 2026-10-23): does the
# coded sample recover a planted link between opposition type (conventional antonyms vs
# opposition set up in context) and the length+syntax part of balance, once construction
# type (marker: none / negation / than / instead-rather) is adjusted for?
#
# Same design as sim_coding.R: 318 non-calibration antithesis pairs with their real scores,
# genres and marker types (cache/aa_pool_v4.tsv, from build_v4_pool.py); 33/65/98/130
# antithesis items for 1-4 batches, drawn stratified by composite-balance quintile; two coders
# with stated error rates, adjudicated disagreements. Opposition type is simulated:
#   logit P(conventional) = a + beta * lensyn_z + gamma * [any marker] + genre effect.
# gamma = -0.7 makes conventional antonyms rarer inside contrastive constructions, so that the
# construction adjustment matters. Two models per draw: the original (y ~ lz + (1|genre)) and
# the v4 one (y ~ lz + frame + (1|genre)).

suppressPackageStartupMessages({ library(lme4); library(parallel) })
args <- commandArgs(trailingOnly = TRUE)
R <- if (length(args)) as.integer(args[1]) else 200
set.seed(20261023)

pool_all <- read.delim("cache/aa_pool_v4.tsv")
pool_all$lz <- as.numeric(scale(pool_all$lensyn))
pool_all$frame <- factor(pool_all$frame, levels = c("none", "negation", "than", "instead_rather"))
pool_all$marked <- as.numeric(pool_all$frame != "none")
pool <- subset(pool_all, calibration == 0)
pool$q <- cut(pool$balance, quantile(pool$balance, 0:5 / 5), include.lowest = TRUE, labels = FALSE)
sizes <- c(33, 65, 98, 130)
coders <- list(good = c(sens = 0.90, spec = 0.90), weaker = c(sens = 0.80, spec = 0.85))
adjudicator_accuracy <- 0.80
genre_sd <- 0.5

draw_order <- function() {
  by_q <- lapply(split(seq_len(nrow(pool)), pool$q), function(i) i[sample.int(length(i))])
  m <- max(lengths(by_q))
  unlist(lapply(seq_len(m), function(k) unlist(lapply(by_q, function(v) if (k <= length(v)) v[k]))))
}
code <- function(truth, q) ifelse(truth == 1, rbinom(length(truth), 1, q["sens"]), rbinom(length(truth), 1, 1 - q["spec"]))

fit <- function(form, y, d) {
  d$y <- y
  m <- tryCatch(suppressMessages(glmer(form, data = d, family = binomial,
                                       control = glmerControl(calc.derivs = FALSE))), error = function(e) NULL)
  if (is.null(m) || !("lz" %in% names(fixef(m)))) return(c(b = NA, se = NA, singular = NA))
  V <- as.matrix(vcov(m)); j <- which(names(fixef(m)) == "lz")
  c(b = unname(fixef(m)["lz"]), se = sqrt(V[j, j]), singular = as.numeric(isSingular(m)))
}

one_rep <- function(rep, p0, beta, gamma, coder) {
  genres <- unique(pool_all$genre)
  u <- setNames(rnorm(length(genres), 0, genre_sd), genres)
  eta0 <- beta * pool_all$lz + gamma * pool_all$marked + u[pool_all$genre]
  a <- uniroot(function(a) mean(plogis(a + eta0)) - p0, c(-15, 15))$root
  truth <- rbinom(nrow(pool_all), 1, plogis(a + eta0))[pool_all$calibration == 0]
  ord <- draw_order(); q <- coders[[coder]]
  c1 <- code(truth, q); c2 <- code(truth, q)
  adj <- ifelse(c1 == c2, c1, ifelse(runif(length(truth)) < adjudicator_accuracy, truth, 1 - truth))
  out <- list()
  for (n in sizes) {
    idx <- ord[seq_len(n)]; d <- pool[idx, ]; y <- adj[idx]
    for (model in c("original", "v4")) {
      form <- if (model == "original") y ~ lz + (1 | genre) else y ~ lz + frame + (1 | genre)
      f <- if (length(unique(y)) < 2) c(b = NA, se = NA, singular = NA) else fit(form, y, d)
      out[[length(out) + 1]] <- data.frame(rep = rep, p0 = p0, beta = beta, gamma = gamma, coder = coder,
                                           n = n, model = model, b = f["b"], se = f["se"], singular = f["singular"])
    }
  }
  do.call(rbind, out)
}

grid <- expand.grid(p0 = c(0.2, 0.4), beta = c(0, 0.5, 1.0), gamma = c(0, -0.7),
                    coder = names(coders), stringsAsFactors = FALSE)
t0 <- Sys.time()
res <- do.call(rbind, lapply(seq_len(nrow(grid)), function(g) {
  do.call(rbind, mclapply(seq_len(R), function(r) one_rep(r, grid$p0[g], grid$beta[g], grid$gamma[g], grid$coder[g]),
                          mc.cores = 10, mc.set.seed = TRUE))
}))
write.table(res, "results/coding_v4_draws.tsv", sep = "\t", row.names = FALSE, quote = FALSE)
res$z <- res$b / res$se
summ <- do.call(rbind, lapply(split(res, list(res$p0, res$beta, res$gamma, res$coder, res$n, res$model), drop = TRUE), function(x) {
  v <- !is.na(x$b)
  data.frame(p0 = x$p0[1], beta = x$beta[1], gamma = x$gamma[1], coder = x$coder[1], n_antithesis = x$n[1],
             model = x$model[1], fits = sum(v), mean_b = mean(x$b[v]), ci_halfwidth = median(1.96 * x$se[v]),
             power_or_fpr = mean(abs(x$z[v]) > 1.96), coverage = mean(abs(x$b[v] - x$beta[1]) <= 1.96 * x$se[v]),
             singular = mean(x$singular[v]))
}))
summ <- summ[order(summ$coder, summ$p0, summ$gamma, summ$beta, summ$n_antithesis, summ$model), ]
write.table(summ, "results/coding_v4_summary.tsv", sep = "\t", row.names = FALSE, quote = FALSE)
cat(sprintf("replicates per cell: %d; elapsed: %.1f min\n", R, as.numeric(difftime(Sys.time(), t0, units = "mins"))))
