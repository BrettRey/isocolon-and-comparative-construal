# Fake-data step 2 (DECISIONS 2026-11-26, item 5): simulated codes through the per-coder arms.
#
# Uses the real round-2 pairs and the spans scored for simulated terms in cache/terms.tsv
# (sim_terms.py). No round-2 codes are read. Each draw:
#   1. true opposition O ~ Bern(0.5); true conventional antonymy L ~ Bern(plogis(a + beta * z)),
#      z = standardized unit-level length+syntax balance, a set so P(L | O) is about 0.14;
#   2. each coder sees O and L with error, tuned to the observed rates (A: about 103 oppositions,
#      9 "opposites"; B: about 88 and 18; about 6 "opposites" shared);
#   3. each coder names terms in her own style, by class (see STYLE below, from the clean codes'
#      term lengths and locations, 2026-11-26), and the pair is scored on spans around them;
#   4. per coder and per arm: glm(conventional ~ scale(balance measure) + construction marker).
# Arms: unit, clause and phrase spans, each on the composite and on length+syntax, plus the
# clause length+syntax arm with log span length as a covariate. A third coder, "uniform", names
# every pair with single words, to separate the span-size effect from coding noise.
# Run from the project root: Rscript analysis/fake-data-2026-11-26/sim_coded.R [draws]

args <- commandArgs(trailingOnly = TRUE)
R <- if (length(args)) as.integer(args[1]) else 500
TRUTH <- if (length(args) > 1) args[2] else "unit"   # where the planted link lives: unit or clause
set.seed(20261126)
here <- "analysis/fake-data-2026-11-26"
d <- read.delim(file.path(here, "cache/terms.tsv"), stringsAsFactors = FALSE)
d <- d[d$flags != "unmatched", ]
lensyn <- function(L, S) (0.40 * L + 0.45 * S) / 0.85
for (lv in c("unit", "clause", "phrase")) {
  d[[paste0(lv, "_lensyn")]] <- lensyn(d[[paste0(lv, "_length")]], d[[paste0(lv, "_syntax")]])
}
d$frame <- factor(d$frame, levels = c("none", "negation", "than", "instead_rather"))
items <- unique(d$item_id)
unit <- d[!duplicated(d$item_id), c("item_id", "frame", "unit_lensyn")]
if (TRUTH == "clause") {
  wc <- aggregate(clause_lensyn ~ item_id, d[d$style == "word", ], mean)
  unit$clause_word <- wc$clause_lensyn[match(unit$item_id, wc$item_id)]
  unit$clause_word[is.na(unit$clause_word)] <- mean(unit$clause_word, na.rm = TRUE)
  unit$z <- as.numeric(scale(unit$clause_word))
} else unit$z <- as.numeric(scale(unit$unit_lensyn))
byitem <- split(d, d$item_id)

CODERS <- list(
  A = list(sensO = 0.85, specO = 0.82, sensL = 0.60, specL = 0.98,
           conv = c(word = 0.72, short = 0.28), ctx = c(word = 0.47, short = 0.44, whole = 0.09)),
  B = list(sensO = 0.72, specO = 0.84, sensL = 0.85, specL = 0.88,
           conv = c(word = 0.61, short = 0.11, whole = 0.28), ctx = c(whole = 0.93, long = 0.07)),
  uniform = list(sensO = 0.72, specO = 0.84, sensL = 0.85, specL = 0.88,
                 conv = c(word = 1), ctx = c(word = 1))
)
ARMS <- c("unit_composite", "unit_lensyn", "clause_composite", "clause_lensyn",
          "phrase_composite", "phrase_lensyn", "clause_lensyn+size")
BETAS <- c(0, 0.75, 1.5)

pick <- function(item, style) {
  rows <- byitem[[item]]
  rows <- rows[rows$style == style, ]
  if (!nrow(rows)) rows <- byitem[[item]][byitem[[item]]$style == "word", ]
  if (!nrow(rows)) return(NULL)
  rows[sample.int(nrow(rows), 1), ]
}

fit_arm <- function(df, arm) {
  meas <- sub("\\+size$", "", arm)
  df <- df[!is.na(df[[meas]]), ]
  if (sum(df$conv) < 2 || sum(!df$conv) < 2) return(c(NA, NA))
  df$x <- as.numeric(scale(df[[meas]]))
  f <- if (grepl("\\+size$", arm)) conv ~ x + frame + log(clause_words) else conv ~ x + frame
  m <- tryCatch(suppressWarnings(glm(f, data = df, family = binomial)), error = function(e) NULL)
  if (is.null(m) || !m$converged) return(c(NA, NA))
  co <- summary(m)$coefficients
  if (!"x" %in% rownames(co)) return(c(NA, NA))
  co["x", 1:2]
}

a_for <- function(beta) {
  f <- function(a) mean(plogis(a + beta * unit$z)) - 0.14
  uniroot(f, c(-10, 5))$root
}

one_draw <- function(beta, a) {
  O <- rbinom(nrow(unit), 1, 0.5)
  L <- rbinom(nrow(unit), 1, plogis(a + beta * unit$z))
  out <- list()
  for (cn in names(CODERS)) {
    p <- CODERS[[cn]]
    yes <- ifelse(O == 1, rbinom(nrow(unit), 1, p$sensO), rbinom(nrow(unit), 1, 1 - p$specO)) == 1
    truth <- O == 1 & L == 1
    conv <- ifelse(truth, rbinom(nrow(unit), 1, p$sensL), rbinom(nrow(unit), 1, 1 - p$specL)) == 1
    idx <- which(yes)
    rows <- lapply(idx, function(i) {
      w <- if (conv[i]) p$conv else p$ctx
      r <- pick(unit$item_id[i], sample(names(w), 1, prob = w))
      if (is.null(r)) return(NULL)
      r$conv <- conv[i]
      r
    })
    df <- do.call(rbind, rows[!vapply(rows, is.null, logical(1))])
    for (arm in ARMS) {
      est <- fit_arm(df, arm)
      out[[length(out) + 1]] <- data.frame(coder = cn, arm = arm, est = est[1], se = est[2],
                                           n_yes = nrow(df), n_conv = sum(df$conv))
    }
  }
  do.call(rbind, out)
}

res <- list()
for (b in BETAS) {
  a <- a_for(b)
  for (s in seq_len(R)) {
    r <- one_draw(b, a)
    r$beta <- b
    r$draw <- s
    res[[length(res) + 1]] <- r
  }
  cat("beta", b, "done\n")
}
res <- do.call(rbind, res)
write.table(res, file.path(here, paste0("results/sim_coded_draws_", TRUTH, ".tsv")), sep = "\t", row.names = FALSE, quote = FALSE)

summ <- do.call(rbind, lapply(split(res, list(res$beta, res$coder, res$arm), drop = TRUE), function(x) {
  ok <- !is.na(x$est)
  lo <- x$est - 1.96 * x$se; hi <- x$est + 1.96 * x$se
  det <- ok & (lo > 0)
  wrong <- ok & (hi < 0)
  data.frame(beta = x$beta[1], coder = x$coder[1], arm = x$arm[1],
             fits = sum(ok), mean_est = mean(x$est[ok]), sd_est = sd(x$est[ok]),
             detect_pos = mean(det[ok]), detect_neg = mean(wrong[ok]),
             mean_est_if_detected = if (any(det)) mean(x$est[det]) else NA,
             n_conv = mean(x$n_conv), n_yes = mean(x$n_yes))
}))
summ <- summ[order(summ$coder, summ$arm, summ$beta), ]
write.table(summ, file.path(here, paste0("results/sim_coded_summary_", TRUTH, ".tsv")), sep = "\t", row.names = FALSE, quote = FALSE)
print(format(summ, digits = 3), row.names = FALSE)
