# Stage 3 of the revision study: the registered analysis (README.md, "The estimand and the model").
# Usage: Rscript analyze.R PAIRS_DIR OUT_DIR [n_boot]
#   PAIRS_DIR holds part-XX.pairs.tsv.gz from stage 2; OUT_DIR gets tables and figures (keep it in run/).
# No gates or pass rules: estimates and intervals only.
suppressPackageStartupMessages({ library(lme4); library(ggplot2) })
args <- commandArgs(trailingOnly = TRUE)
pairs_dir <- args[1]; out <- args[2]; n_boot <- if (length(args) > 2) as.integer(args[3]) else 1000
dir.create(out, showWarnings = FALSE, recursive = TRUE)
set.seed(20261129)

files <- sort(list.files(pairs_dir, pattern = "pairs\\.tsv\\.gz$", full.names = TRUE))
d <- do.call(rbind, lapply(files, function(f) {
  x <- read.delim(gzfile(f), colClasses = "character", na.strings = character(0))
  x$part <- sub("\\.pairs\\.tsv\\.gz$", "", basename(f)); x
}))
num <- c("weight", "anon", "bot", "semi_auto", "minor", "n_removed", "n_added", "ratio", "sent_len_b", "sent_len_a",
         grep("_score_|_balance_|word_len_", names(d), value = TRUE))
for (v in intersect(num, names(d))) d[[v]] <- suppressWarnings(as.numeric(d[[v]]))
d$page <- paste(d$part, d$page_id)
cat(sprintf("%d rows from %d parts, %d articles\n", nrow(d), length(files), length(unique(d$page))))

STRUCT <- c(adversative = "coordination", list = "coordination", disjunction = "coordination")
kept <- d[d$status == "kept", ]
kept$group <- kept$group_b
kept$structure_g <- ifelse(kept$group %in% names(STRUCT), "coordination", "subordination")
kept$before <- kept$isocolon_score_b; kept$after <- kept$isocolon_score_a; kept$delta <- kept$after - kept$before
kept$clausal <- kept$level_b == "clausal" & kept$level_a == "clausal"
kept$touched <- kept$touch_u1 == "1" | kept$touch_u2 == "1"

# ---------------------------------------------------------------- counts and noise floor
tab_status <- as.data.frame(table(status = d$status, structure = d$structure))
write.table(tab_status, file.path(out, "counts_status.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
wmean <- function(x, w) sum(w * x) / sum(w)
wsd <- function(x, w) sqrt(sum(w * (x - wmean(x, w))^2) / sum(w))
noise <- kept[kept$clausal & kept$bot == 0 & !kept$touched, ]
nf <- do.call(rbind, lapply(split(noise, noise$group), function(x)
  data.frame(group = x$group[1], n = nrow(x), mean_delta = wmean(x$delta, x$weight), sd_delta = wsd(x$delta, x$weight),
             share_changed = wmean(as.numeric(abs(x$delta) > 0), x$weight))))
nf <- rbind(nf, data.frame(group = "ALL", n = nrow(noise), mean_delta = wmean(noise$delta, noise$weight),
                           sd_delta = wsd(noise$delta, noise$weight), share_changed = wmean(as.numeric(abs(noise$delta) > 0), noise$weight)))
write.table(nf, file.path(out, "noise_floor.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)

# ---------------------------------------------------------------- primary rows
P <- kept[kept$clausal & kept$bot == 0 & kept$touched, ]
centre <- wmean(P$before, P$weight)
P$before_c <- P$before - centre
cat(sprintf("primary rows %d, articles %d, pooled mean before-score %.4f\n", nrow(P), length(unique(P$page)), centre))

# per-article sufficient statistics for a weighted regression of after on before_c, by label
suff <- function(df, label) {
  k <- paste(df$page, df[[label]], sep = "\r")
  s <- rowsum(cbind(w = df$weight, wb = df$weight * df$before_c, wa = df$weight * df$after,
                    wbb = df$weight * df$before_c^2, wab = df$weight * df$before_c * df$after), k, reorder = FALSE)
  parts <- do.call(rbind, strsplit(rownames(s), "\r", fixed = TRUE))
  data.frame(page = parts[, 1], label = parts[, 2], s, row.names = NULL)
}
est_from <- function(s) {           # s: summed statistics by label -> estimand (intercept at centre minus centre)
  bbar <- s$wb / s$w; abar <- s$wa / s$w
  sxx <- s$wbb - s$w * bbar^2; sxy <- s$wab - s$w * bbar * abar
  beta <- sxy / sxx
  alpha <- abar - beta * bbar
  data.frame(label = s$label, n_w = s$w, alpha = alpha, beta = beta, estimand = alpha - centre,
             plain = abar - (bbar + centre))   # plain = the group's own mean change, no adjustment
}
fit_labels <- function(df, label, contrasts, what = "estimand") {
  S <- suff(df, label)
  M <- as.matrix(S[, c("w", "wb", "wa", "wbb", "wab")]); L <- S$label
  agg <- function(rows) { a <- rowsum(M[rows, , drop = FALSE], L[rows]); est_from(data.frame(label = rownames(a), a)) }
  point <- agg(seq_len(nrow(S)))
  pages <- unique(S$page); idx <- split(seq_len(nrow(S)), S$page)
  boots <- replicate(n_boot, {
    pick <- sample(pages, length(pages), replace = TRUE)
    e <- agg(unlist(idx[pick], use.names = FALSE)); setNames(e[[what]], e$label)[point$label]
  })
  boots <- matrix(boots, nrow = nrow(point), dimnames = list(point$label, NULL))
  ci <- t(apply(boots, 1, quantile, c(0.025, 0.975), na.rm = TRUE))
  res <- data.frame(measure = what, point, se = apply(boots, 1, sd, na.rm = TRUE), lo = ci[, 1], hi = ci[, 2], row.names = NULL)
  con <- do.call(rbind, lapply(contrasts, function(cc) {
    if (!all(cc %in% point$label)) return(NULL)
    dd <- boots[cc[1], ] - boots[cc[2], ]
    data.frame(measure = what, contrast = paste(cc[1], "-", cc[2]),
               estimate = point[[what]][point$label == cc[1]] - point[[what]][point$label == cc[2]],
               se = sd(dd, na.rm = TRUE), lo = quantile(dd, 0.025, na.rm = TRUE), hi = quantile(dd, 0.975, na.rm = TRUE), row.names = NULL)
  }))
  list(groups = res, contrasts = con)
}
P$pooled <- ifelse(P$group %in% c("cause", "temporal", "condition"), "non_target_sub",
                   ifelse(P$group %in% c("adversative", "contrast"), "narrow_target", P$group))
CG <- list(c("adversative", "list"), c("adversative", "disjunction"), c("contrast", "concession"))
CP <- list(c("contrast", "non_target_sub"), c("concession", "non_target_sub"), c("narrow_target", "non_target_sub"))
# Adjusted for the before-score (the registered estimand) and plain mean change, side by side: groups that
# start at different levels can differ after adjustment by regression to their own means alone (Lord's paradox).
fits <- lapply(c("estimand", "plain"), function(wt) list(g = fit_labels(P, "group", CG, wt), p = fit_labels(P, "pooled", CP, wt)))
write.table(do.call(rbind, lapply(fits, function(f) f$g$groups)), file.path(out, "primary_groups.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
write.table(do.call(rbind, lapply(fits, function(f) f$p$groups)), file.path(out, "primary_pooled.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
write.table(do.call(rbind, lapply(fits, function(f) rbind(f$g$contrasts, f$p$contrasts))), file.path(out, "primary_contrasts.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
# The same model on the noise-floor rows (edit touched neither unit): any group gap here is artefact.
noise$before_c <- noise$before - centre
noise$pooled <- ifelse(noise$group %in% c("cause", "temporal", "condition"), "non_target_sub",
                       ifelse(noise$group %in% c("adversative", "contrast"), "narrow_target", noise$group))
nfits <- lapply(c("estimand", "plain"), function(wt) list(g = fit_labels(noise, "group", CG, wt), p = fit_labels(noise, "pooled", CP, wt)))
write.table(do.call(rbind, lapply(nfits, function(f) rbind(f$g$contrasts, f$p$contrasts))), file.path(out, "noise_floor_contrasts.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)

# ---------------------------------------------------------------- lme4 check (unweighted, article intercept)
m <- lmer(after ~ 0 + group + group:before_c + (1 | page), data = P, REML = FALSE,
          control = lmerControl(calc.derivs = FALSE))
fe <- fixef(m); se <- sqrt(diag(vcov(m)))
ints <- grep("^group[^:]+$", names(fe))
write.table(data.frame(group = sub("^group", "", names(fe)[ints]), estimand = fe[ints] - centre, se = se[ints]),
            file.path(out, "check_lmer.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
capture.output(print(VarCorr(m)), file = file.path(out, "check_lmer_varcorr.txt"))

# ---------------------------------------------------------------- figures (shown before any model in the write-up)
lab <- function(g) factor(g, levels = c("adversative", "list", "disjunction", "contrast", "concession", "cause", "temporal", "condition", "while", "since"))
long <- rbind(data.frame(group = P$group, when = "before", score = P$before, w = P$weight),
              data.frame(group = P$group, when = "after", score = P$after, w = P$weight))
long$group <- lab(long$group)
g1 <- ggplot(long, aes(score, weight = w, colour = when)) + geom_density(adjust = 1.2) + facet_wrap(~group, scales = "free_y") +
  labs(x = "composite score", y = "density", colour = NULL, title = "Before and after rewording, primary rows") + theme_minimal(base_size = 10)
ggsave(file.path(out, "fig_before_after.png"), g1, width = 9, height = 6, dpi = 150)
P$bin <- cut(P$before, breaks = seq(0, 1, 0.05), include.lowest = TRUE)
bins <- do.call(rbind, lapply(split(P, list(P$group, P$bin), drop = TRUE), function(x)
  data.frame(group = x$group[1], before = wmean(x$before, x$weight), delta = wmean(x$delta, x$weight), n = nrow(x))))
bins <- bins[bins$n >= 20, ]
bins$group <- lab(bins$group)
g2 <- ggplot(bins, aes(before, delta, colour = group)) + geom_hline(yintercept = 0, colour = "grey60") + geom_line() + geom_point(aes(size = n)) +
  scale_size_area(max_size = 3) + labs(x = "before-score (bin mean)", y = "mean change on rewording", title = "Change against starting balance (bins with 20+ rows)") +
  theme_minimal(base_size = 10)
ggsave(file.path(out, "fig_change_by_before.png"), g2, width = 8, height = 5, dpi = 150)

# ---------------------------------------------------------------- secondary
sw <- d[d$status == "switched", ]
sw$delta <- sw$isocolon_score_a - sw$isocolon_score_b
if (nrow(sw)) {
  st <- aggregate(cbind(delta = sw$delta * sw$weight, w = sw$weight) ~ group_b + group_a, data = sw, sum)
  st$mean_delta <- st$delta / st$w; st$n <- aggregate(delta ~ group_b + group_a, data = sw, length)$delta
  write.table(st[order(-st$n), c("group_b", "group_a", "n", "mean_delta")], file.path(out, "secondary_switched.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
}
ad <- d[d$status == "added" & d$level_a == "clausal" & d$bot == 0, ]
cmp <- do.call(rbind, lapply(split(ad, ad$group_a), function(x) {
  k <- P[P$group == x$group_a[1], ]
  data.frame(group = x$group_a[1], n_added = nrow(x), mean_added = wmean(x$isocolon_score_a, x$weight),
             mean_kept_after = if (nrow(k)) wmean(k$after, k$weight) else NA)
}))
write.table(cmp, file.path(out, "secondary_added.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
Ph <- kept[!kept$clausal & kept$bot == 0 & kept$touched, ]
if (nrow(Ph) > 100) {
  Ph$before_c <- Ph$before - centre
  write.table(rbind(fit_labels(Ph, "group", CG)$groups, fit_labels(Ph, "group", CG, "plain")$groups),
              file.path(out, "secondary_phrasal.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
}
sens <- kept[kept$clausal & kept$touched, ]
sens$before_c <- sens$before - centre
for (flag in c("bot", "minor", "anon", "semi_auto")) {
  for (v in 0:1) {
    x <- sens[sens[[flag]] == v, ]
    if (nrow(x) < 200) next
    r <- fit_labels(x, "group", list(c("adversative", "list"), c("contrast", "concession")))
    write.table(cbind(subset = paste0(flag, "=", v), r$groups), file.path(out, "secondary_sensitivity.tsv"), sep = "\t",
                row.names = FALSE, quote = FALSE, append = file.exists(file.path(out, "secondary_sensitivity.tsv")),
                col.names = !file.exists(file.path(out, "secondary_sensitivity.tsv")))
  }
}
comp <- do.call(rbind, lapply(c("length_score", "syntax_score", "lexical_score", "word_token_balance"), function(k) {
  x <- P; x$after <- x[[paste0(k, "_a")]]; x$before <- x[[paste0(k, "_b")]]
  cx <- wmean(x$before, x$weight); x$before_c <- x$before - cx
  old <- centre; centre <<- cx
  r <- fit_labels(x, "group", list())$groups; centre <<- old
  cbind(component = k, r[, c("label", "estimand", "se", "lo", "hi")])
}))
write.table(comp, file.path(out, "secondary_components.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)

# ---------------------------------------------------------------- whole-history lineages (lineage.py)
lf <- file.path(pairs_dir, "lineages.tsv.gz")
if (file.exists(lf)) {
  H <- read.delim(gzfile(lf), colClasses = "character")
  for (v in c("weight", "steps", "any_touch_nonbot", "isocolon_score_first", "isocolon_score_last")) H[[v]] <- as.numeric(H[[v]])
  H <- H[H$level_first == "clausal" & H$level_last == "clausal" & H$any_touch_nonbot == 1, ]
  H$page <- paste(H$part, H$page_id); H$before <- H$isocolon_score_first; H$after <- H$isocolon_score_last
  H$pooled <- ifelse(H$group %in% c("cause", "temporal", "condition"), "non_target_sub",
                     ifelse(H$group %in% c("adversative", "contrast"), "narrow_target", H$group))
  old_c <- centre; centre <- wmean(H$before, H$weight); H$before_c <- H$before - centre
  hf <- lapply(c("estimand", "plain"), function(wt) list(g = fit_labels(H, "group", CG, wt), p = fit_labels(H, "pooled", CP, wt)))
  centre <- old_c
  write.table(do.call(rbind, lapply(hf, function(f) f$g$groups)), file.path(out, "secondary_history_groups.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
  write.table(do.call(rbind, lapply(hf, function(f) rbind(f$g$contrasts, f$p$contrasts))), file.path(out, "secondary_history_contrasts.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
  write.table(as.data.frame(table(group = H$group, steps = pmin(H$steps, 5))), file.path(out, "secondary_history_steps.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
}

# ---------------------------------------------------------------- brms check on a subsample of articles
if (requireNamespace("brms", quietly = TRUE) && length(unique(P$page)) > 50) {
  pk <- sample(unique(P$page), min(2000, length(unique(P$page))))
  Q <- P[P$page %in% pk, ]
  b <- brms::brm(after ~ 0 + group + group:before_c + (1 | page), data = Q, chains = 4, iter = 1500, cores = 4,
                 prior = c(brms::set_prior("normal(0.5, 1)", class = "b"), brms::set_prior("normal(0, 0.2)", class = "sd")),
                 refresh = 0, silent = 2, seed = 20261129)
  s <- brms::fixef(b)
  s <- s[grepl("^group[^:]+$", rownames(s)), , drop = FALSE]
  write.table(data.frame(group = sub("^group", "", rownames(s)), estimand = s[, "Estimate"] - centre, se = s[, "Est.Error"],
                         lo = s[, "Q2.5"] - centre, hi = s[, "Q97.5"] - centre, rhat = max(brms::rhat(b), na.rm = TRUE)),
              file.path(out, "check_brms_subsample.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
}
cat("done\n")
