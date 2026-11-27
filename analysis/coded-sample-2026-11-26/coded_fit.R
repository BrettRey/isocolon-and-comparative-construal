# The coded-sample analysis (DECISIONS 2026-11-26, item 5): every arm on a fixed list,
# side by side, for each coder and for the pooled two-coder error model.
#
# Inputs (see README.md for the full contract):
#   codes  clean-file format (coder, batch, item_id, opposition, term_1, term_2, location,
#          opposites_alone, use, classical_antithesis, ...), one row per coder x item
#   pairs  score_terms.py's pairs.tsv (whole-unit scores, construction marker, genre, label)
#   spans  score_terms.py's spans.tsv (clause and phrase scores per coder x item x linking rule)
# The fake-data run (analysis/fake-data-2026-11-26/sim_stage2.R) calls these same functions.
#
# Comparison set (2026-11-22 point c; 2026-11-01): a coder's pair enters only when that coder
# coded an opposition ("yes") and answered Q4 "opposites" or "context". Q4 "unsure" is in
# neither class and is counted. No count cutoff (point d): every arm is fitted however few
# pairs are in the rarer class, and that number is reported beside the estimate.

suppressPackageStartupMessages({
  library(brms)
  library(rstan)
})

CF_DIR <- "analysis/coded-sample-2026-11-26"
CF_SETTINGS <- list(chains = 4, iter = 2000, adapt_delta = 0.95, seed = 20261201, refit = TRUE)
# Convergence rule (DECISIONS 2026-11-26, fixed-choices entry, item 7): a fit with any R-hat above
# 1.01 or any divergent transition is refit once with these settings; if it's still flagged, it's
# reported with the flag (column `problem`), never dropped. Runs whose settings lack `refit = TRUE`
# (the fake-data runs) don't refit.
CF_REFIT <- list(chains = 4, iter = 4000, adapt_delta = 0.99)
CF_PRIOR_B <- c(primary = 1, wide = 2.5)
CF_PRIOR_ACC <- c(primary = 1, acc2 = 2)  # SD of the pooled model's four accuracy priors
CF_PRIOR_MU <- c(fa = -1.4, dsens = 2.5, fc = -2, dconv = 3)  # their centres, the same for each coder
CF_FRAMES <- c("none", "negation", "than", "instead_rather")

# ---------------------------------------------------------------- the arm list

cf_arm <- function(id, status, model, level = "unit", measure, rule = "A", construction = "markers",
                   size = "none", prior = "primary", lobo = FALSE, outcome = "q4", note = "") {
  data.frame(id = id, status = status, model = model, level = level, measure = measure, rule = rule,
             construction = construction, size = size, prior = prior, lobo = lobo, outcome = outcome,
             note = note, stringsAsFactors = FALSE)
}

cf_arms <- function() {
  a <- list()
  add <- function(...) a[[length(a) + 1]] <<- cf_arm(...)
  for (m in c("composite", "lensyn")) {
    add(paste0("P_unit_", m), "primary", "coder", measure = m,
        note = "whole-unit primary (2026-11-26); must hold on both measures (2026-10-23)")
    add(paste0("P_pooled_unit_", m), "primary", "pooled", measure = m,
        note = "pooled two-coder error model, beside the per-coder estimates (2026-11-26 item 4)")
  }
  for (m in c("composite", "lensyn")) {
    add(paste0("S_unit_", m, "_noconstruction"), "sensitivity", "coder", measure = m, construction = "none",
        note = "comparison ignoring construction type (2026-10-23)")
    add(paste0("S_unit_", m, "_q5"), "sensitivity", "coder", measure = m, construction = "q5",
        note = "coder's Q5 answer as the construction indicator (2026-10-23)")
    add(paste0("S_unit_", m, "_size"), "sensitivity", "coder", measure = m, size = "unit",
        note = "whole unit with log mean unit length (pair size) as a covariate")
    add(paste0("S_unit_", m, "_prior2.5"), "sensitivity", "coder", measure = m, prior = "wide",
        note = "slope and construction priors normal(0, 2.5)")
    add(paste0("S_unit_", m, "_lobo"), "sensitivity", "coder", measure = m, lobo = TRUE,
        note = "each batch of 50 left out in turn (2026-11-22 point e)")
    add(paste0("S_unit_", m, "_both"), "sensitivity", "both", measure = m,
        note = "rarer class = both coders say opposites (2026-11-22 point b)")
    add(paste0("S_unit_", m, "_either"), "sensitivity", "either", measure = m,
        note = "rarer class = either coder says opposites (2026-11-22 point b)")
    add(paste0("S_pooled_unit_", m, "_prior2.5"), "sensitivity", "pooled", measure = m, prior = "wide",
        note = "pooled model with regression priors normal(0, 2.5)")
    add(paste0("S_pooled_unit_", m, "_acc2"), "sensitivity", "pooled", measure = m, prior = "acc2",
        note = "pooled model with accuracy priors SD 2, same centres (stage 2, S3)")
    for (lv in c("clause", "phrase")) {
      for (r in c("A", "B", "C", "E", "Awide", "Ewide")) {
        add(paste0("S_", lv, "_", m, "_", r), "sensitivity", "coder", level = lv, measure = m, rule = r,
            note = if (r == "A") "registered local span; linking-only rule A (no local span)"
                   else paste("linking-only rule", r))
      }
    }
    add(paste0("S_clause_", m, "_spansize"), "sensitivity", "coder", level = "clause", measure = m,
        size = "span", note = "clause span with log clause-span length as a covariate (2026-11-26 item 2)")
  }
  # Exploratory (2026-11-26 linking-rule entry, item 3). WordNet arms replace the Q4 class with a
  # WordNet direct-antonym flag (score_terms.py); the per-coder ones take every coded opposition
  # whose terms both matched, Q4 answer or not.
  for (m in c("composite", "lensyn")) {
    add(paste0("X_wordnet_terms_", m), "exploratory", "coder", measure = m, outcome = "wn_terms",
        note = "WordNet antonyms between any content lemmas of the two named terms (as logged)")
    add(paste0("X_wordnet_heads_", m), "exploratory", "coder", measure = m, outcome = "wn_heads",
        note = "WordNet antonyms between the two terms' head lemmas: term length adds no chances")
    add(paste0("X_wordnet_units_", m), "exploratory", "units", measure = m, size = "unit", outcome = "wn_units",
        note = "WordNet antonyms between the two units, no coder input, all 200 pairs; pair size as a covariate")
    for (lv in c("clause", "phrase")) {
      add(paste0("X_", lv, "_", m, "_notrim"), "exploratory", "coder", level = lv, measure = m, rule = "Anotrim",
          note = "registered span without edge trimming; linking-only rule A")
    }
  }
  do.call(rbind, a)
}

# Arms logged but not yet in cf_arms(); none at present (the WordNet and no-trimming arms were
# added on 2026-11-26).
CF_NOT_IMPLEMENTED <- data.frame(id = character(0), status = character(0), note = character(0),
                                 stringsAsFactors = FALSE)

# ---------------------------------------------------------------- data

cf_lensyn <- function(L, S) (0.40 * L + 0.45 * S) / 0.85

cf_prepare_pairs <- function(pairs) {
  for (m in c("composite", "length", "syntax", "lexical")) pairs[[paste0("unit_", m)]] <- as.numeric(pairs[[paste0("unit_", m)]])
  pairs$unit_lensyn <- cf_lensyn(pairs$unit_length, pairs$unit_syntax)
  pairs$frame <- factor(pairs$frame, levels = CF_FRAMES)
  pairs$genre <- factor(pairs$genre)
  pairs$log_size <- log(as.numeric(pairs$unit_words))
  for (m in c("composite", "lensyn")) pairs[[paste0("zunit_", m)]] <- as.numeric(scale(pairs[[paste0("unit_", m)]]))
  pairs$zlog_size <- as.numeric(scale(pairs$log_size))
  pairs
}

cf_prepare_spans <- function(spans) {
  for (lv in c("clause", "phrase")) {
    for (m in c("composite", "length", "syntax", "lexical")) {
      v <- paste0(lv, "_", m)
      spans[[v]] <- suppressWarnings(as.numeric(spans[[v]]))
    }
    spans[[paste0(lv, "_lensyn")]] <- cf_lensyn(spans[[paste0(lv, "_length")]], spans[[paste0(lv, "_syntax")]])
    spans[[paste0(lv, "_words")]] <- suppressWarnings(as.numeric(spans[[paste0(lv, "_words")]]))
  }
  spans
}

cf_q4 <- function(codes) {
  yes <- codes$opposition == "yes"
  cls <- ifelse(yes & codes$opposites_alone == "opposites", "opposites",
         ifelse(yes & codes$opposites_alone == "context", "context",
         ifelse(yes, "q4 unsure", "no opposition")))
  cls
}

cf_q5 <- function(use) factor(ifelse(use %in% c("rejected", "scale"), use, "other"),
                              levels = c("other", "rejected", "scale"))

# One coder's analysis set for one arm.
cf_data_coder <- function(codes, pairs, spans, arm, coder) {
  cd <- codes[codes$coder == coder, ]
  cd$class <- cf_q4(cd)
  wn <- arm$outcome != "q4"
  cd <- if (wn) cd[cd$opposition == "yes", ] else cd[cd$class %in% c("opposites", "context"), ]
  d <- merge(cd[, c("item_id", "class", "use")], pairs, by = "item_id")
  if (wn) {  # WordNet flag on the coder's named terms (same on every linking rule; read from C)
    sc <- spans[spans$coder == coder & spans$rule == "C", ]
    v <- if (arm$outcome %in% names(sc)) sc[[arm$outcome]] else rep(NA, nrow(sc))
    d$conv <- suppressWarnings(as.integer(v[match(d$item_id, sc$item_id)]))
    d <- d[!is.na(d$conv), ]
  } else d$conv <- as.integer(d$class == "opposites")
  if (arm$level == "unit") {
    d$x <- d[[paste0("zunit_", arm$measure)]]
  } else {
    sp <- spans[spans$coder == coder & spans$rule == arm$rule, ]
    v <- paste0(arm$level, "_", arm$measure)
    d$raw <- sp[[v]][match(d$item_id, sp$item_id)]
    d$span_words <- sp[[paste0(arm$level, "_words")]][match(d$item_id, sp$item_id)]
    d <- d[!is.na(d$raw), ]
    d$x <- if (nrow(d) > 1) as.numeric(scale(d$raw)) else d$raw
    d$zlog_span <- if (nrow(d) > 1) as.numeric(scale(log(d$span_words))) else 0
  }
  d$q5 <- cf_q5(d$use)
  d
}

# The coder-free WordNet arm: every pair, flag from the two units (blank until JOIN_ALLOWED).
cf_data_units <- function(pairs, arm) {
  v <- if (arm$outcome %in% names(pairs)) pairs[[arm$outcome]] else rep(NA, nrow(pairs))
  d <- pairs
  d$conv <- suppressWarnings(as.integer(v))
  d <- d[!is.na(d$conv), ]
  d$x <- d[[paste0("zunit_", arm$measure)]]
  d
}

# Both-coder and either-coder classes (2026-11-22 point b): the set is every pair that at
# least one coder coded as an opposition with a definite Q4 answer.
cf_data_joint <- function(codes, pairs, arm) {
  codes$class <- cf_q4(codes)
  items <- unique(codes$item_id[codes$class %in% c("opposites", "context")])
  coders <- unique(codes$coder)
  opp <- sapply(items, function(i) {
    k <- codes$class[codes$item_id == i]
    if (arm$model == "both") all(k == "opposites") && length(k) == length(coders) else any(k == "opposites")
  })
  d <- merge(data.frame(item_id = items, conv = as.integer(opp)), pairs, by = "item_id")
  d$x <- d[[paste0("zunit_", arm$measure)]]
  d
}

cf_formula <- function(arm) {
  rhs <- "x"
  if (arm$construction == "markers") rhs <- c(rhs, "frame")
  if (arm$construction == "q5") rhs <- c(rhs, "q5")
  if (arm$size == "unit") rhs <- c(rhs, "zlog_size")
  if (arm$size == "span") rhs <- c(rhs, "zlog_span")
  as.formula(paste("conv ~", paste(rhs, collapse = " + "), "+ (1 | genre)"))
}

# ---------------------------------------------------------------- fitting

cf_templates <- new.env()

cf_brms_template <- function(prior, settings) {
  prior <- if (prior == "wide") "wide" else "primary"
  key <- paste0("b", prior)
  if (!is.null(cf_templates[[key]])) return(cf_templates[[key]])
  set.seed(1)
  n <- 60
  toy <- data.frame(conv = rbinom(n, 1, 0.3), x = rnorm(n), zlog_size = rnorm(n),
                    frame = factor(sample(CF_FRAMES, n, TRUE), levels = CF_FRAMES),
                    genre = factor(sample(letters[1:6], n, TRUE)))
  pr <- c(set_prior("student_t(3, 0, 2.5)", class = "Intercept"),
          set_prior(sprintf("normal(0, %g)", CF_PRIOR_B[[prior]]), class = "b"),
          set_prior("normal(0, 1)", class = "sd"))
  fit <- brm(conv ~ x + frame + (1 | genre), data = toy, family = bernoulli(), prior = pr,
             chains = 1, iter = 500, refresh = 0, silent = 2, backend = "rstan", seed = 1)
  cf_templates[[key]] <- fit
  fit
}

cf_fit_brms <- function(d, arm, settings = CF_SETTINGS) {
  tmpl <- cf_brms_template(arm$prior, settings)  # (per-coder arms use only primary and wide)
  d$genre <- droplevels(factor(d$genre))
  if ("frame" %in% names(d)) d$frame <- droplevels(d$frame)
  if ("q5" %in% names(d)) d$q5 <- droplevels(d$q5)
  f <- cf_formula(arm)
  # a construction factor with one level left can't enter
  for (v in c("frame", "q5")) if (v %in% all.vars(f) && nlevels(d[[v]]) < 2) f <- update(f, as.formula(paste(". ~ . -", v)))
  if (nlevels(d$genre) < 2) f <- update(f, . ~ . - (1 | genre) + 1)
  fit <- tryCatch(suppressWarnings(suppressMessages(
    update(tmpl, formula. = f, newdata = d, recompile = FALSE, chains = settings$chains, iter = settings$iter,
           cores = 1, refresh = 0, silent = 2, seed = settings$seed,
           control = list(adapt_delta = settings$adapt_delta)))), error = function(e) e)
  if (inherits(fit, "error")) return(cf_row(NA, n = nrow(d), n_conv = sum(d$conv), msg = conditionMessage(fit)))
  dr <- as_draws_df(fit, variable = "b_x")$b_x
  rh <- suppressWarnings(max(brms::rhat(fit), na.rm = TRUE))
  np <- nuts_params(fit)
  cf_row(dr, n = nrow(d), n_conv = sum(d$conv), rhat = rh, ndiv = sum(np$Value[np$Parameter == "divergent__"]))
}

cf_fit_glm <- function(d, arm) {
  f <- update(cf_formula(arm), . ~ . - (1 | genre))
  for (v in c("frame", "q5")) if (v %in% all.vars(f) && length(unique(d[[v]])) < 2) f <- update(f, as.formula(paste(". ~ . -", v)))
  m <- tryCatch(suppressWarnings(glm(f, data = d, family = binomial)), error = function(e) NULL)
  if (is.null(m) || !m$converged || !"x" %in% names(coef(m)) || is.na(coef(m)["x"]))
    return(cf_row(NA, n = nrow(d), n_conv = sum(d$conv), msg = "glm failed"))
  co <- summary(m)$coefficients["x", 1:2]
  r <- cf_row(NA, n = nrow(d), n_conv = sum(d$conv))
  r$est <- co[1]; r$mean <- co[1]; r$sd <- co[2]; r$lo <- co[1] - 1.96 * co[2]; r$hi <- co[1] + 1.96 * co[2]
  r$msg <- ""
  r
}

cf_row <- function(draws, n, n_conv, rhat = NA, ndiv = NA, msg = "") {
  ok <- length(draws) > 1 || !is.na(draws[1])
  data.frame(n = n, n_conv = n_conv, n_ctx = n - n_conv,
             est = if (ok) median(draws) else NA, mean = if (ok) mean(draws) else NA,
             sd = if (ok) sd(draws) else NA,
             lo = if (ok) unname(quantile(draws, 0.025)) else NA,
             hi = if (ok) unname(quantile(draws, 0.975)) else NA,
             rhat = rhat, ndiv = ndiv, msg = msg, stringsAsFactors = FALSE)
}

cf_pooled_model <- local({
  sm <- NULL
  function() {
    if (is.null(sm)) {
      rstan_options(auto_write = TRUE)
      sm <<- stan_model(file.path(CF_DIR, "pooled.stan"))
    }
    sm
  }
})

# prior_mu: per-coder centres as a list of four vectors named as in CF_PRIOR_MU; NULL (the
# registered run) gives every coder CF_PRIOR_MU. Only the fake-data checks pass it.
cf_pooled_data <- function(codes, pairs, arm, prior_mu = NULL) {
  coders <- sort(unique(codes$coder))
  codes$class <- cf_q4(codes)
  R <- matrix(0L, nrow(pairs), length(coders))
  for (j in seq_along(coders)) {
    cd <- codes[codes$coder == coders[j], ]
    k <- cd$class[match(pairs$item_id, cd$item_id)]
    R[, j] <- ifelse(is.na(k), 0L, ifelse(k == "no opposition", 1L, ifelse(k == "context", 2L,
              ifelse(k == "opposites", 3L, 4L))))
  }
  Fm <- model.matrix(~ frame, pairs)[, -1, drop = FALSE]
  g <- as.integer(droplevels(pairs$genre))
  list(N = nrow(pairs), C = length(coders), x = pairs[[paste0("zunit_", arm$measure)]], K = ncol(Fm), F = Fm,
       G = max(g), g = g, R = R,
       prior_b_sd = CF_PRIOR_B[[if (arm$prior == "wide") "wide" else "primary"]],
       prior_acc_sd = CF_PRIOR_ACC[[if (arm$prior == "acc2") "acc2" else "primary"]],
       mu_fa = if (is.null(prior_mu)) rep(CF_PRIOR_MU[["fa"]], length(coders)) else prior_mu$fa,
       mu_dsens = if (is.null(prior_mu)) rep(CF_PRIOR_MU[["dsens"]], length(coders)) else prior_mu$dsens,
       mu_fc = if (is.null(prior_mu)) rep(CF_PRIOR_MU[["fc"]], length(coders)) else prior_mu$fc,
       mu_dconv = if (is.null(prior_mu)) rep(CF_PRIOR_MU[["dconv"]], length(coders)) else prior_mu$dconv,
       coders = coders)
}

cf_fit_pooled <- function(codes, pairs, arm, settings = CF_SETTINGS, prior_mu = NULL) {
  sd <- cf_pooled_data(codes, pairs, arm, prior_mu)
  coders <- sd$coders
  sd$coders <- NULL
  fit <- tryCatch(suppressWarnings(sampling(cf_pooled_model(), data = sd, chains = settings$chains, iter = settings$iter,
                                            cores = 1, refresh = 0, seed = settings$seed,
                                            control = list(adapt_delta = settings$adapt_delta))),
                  error = function(e) e)
  if (inherits(fit, "error")) return(cf_row(NA, n = sd$N, n_conv = NA, msg = conditionMessage(fit)))
  s <- summary(fit, pars = c("a0", "b0", "a1", "beta", "tau", "fa", "dsens", "fc", "dconv"))$summary
  dr <- rstan::extract(fit, pars = "beta")$beta
  r <- cf_row(dr, n = sd$N, n_conv = sum(sd$R == 3), rhat = max(s[, "Rhat"], na.rm = TRUE),
              ndiv = rstan::get_num_divergent(fit))
  ex <- rstan::extract(fit, pars = c("fa", "dsens", "fc", "dconv"))
  for (j in seq_along(coders)) {
    r[[paste0("sensO_", coders[j])]] <- median(plogis(ex$fa[, j] + ex$dsens[, j]))
    r[[paste0("specO_", coders[j])]] <- median(1 - plogis(ex$fa[, j]))
    r[[paste0("sensL_", coders[j])]] <- median(plogis(ex$fc[, j] + ex$dconv[, j]))
    r[[paste0("specL_", coders[j])]] <- median(1 - plogis(ex$fc[, j]))
  }
  r
}

# ---------------------------------------------------------------- one run

# Run the arms in `arms` (default: all) and return one row per fit.
# models: which estimators to use for per-coder arms ("brms" is the registered one; "glm" is
# for fake-data comparison only).
cf_run <- function(codes, pairs, spans, arms = cf_arms(), models = "brms", settings = CF_SETTINGS) {
  pairs <- cf_prepare_pairs(pairs)
  spans <- cf_prepare_spans(spans)
  coders <- sort(unique(codes$coder))
  out <- list()
  keep <- function(r, arm, coder, model, left_out = NA) {
    out[[length(out) + 1]] <<- cbind(data.frame(arm = arm$id, status = arm$status, coder = coder, model = model,
                                                left_out = left_out, stringsAsFactors = FALSE), r)
  }
  for (k in seq_len(nrow(arms))) {
    arm <- arms[k, ]
    if (arm$model == "pooled") {
      keep(cf_with_refit(function(s) cf_fit_pooled(codes, pairs, arm, s), settings), arm, "pooled", "pooled")
      next
    }
    sets <- if (arm$model %in% c("both", "either")) list(cf_data_joint(codes, pairs, arm))
            else if (arm$model == "units") list(cf_data_units(pairs, arm))
            else lapply(coders, function(c) cf_data_coder(codes, pairs, spans, arm, c))
    names(sets) <- if (arm$model %in% c("both", "either", "units")) arm$model else coders
    for (cn in names(sets)) {
      d <- sets[[cn]]
      if (!nrow(d)) {  # e.g. WordNet flags not computed (no nltk, or the unit flag still sealed)
        keep(cf_row(NA, n = 0, n_conv = 0, msg = paste("no rows for", arm$outcome)), arm, cn, models[1])
        next
      }
      for (mdl in models) {
        fit_one <- function(dd) if (mdl == "brms") cf_with_refit(function(s) cf_fit_brms(dd, arm, s), settings)
                                else cf_fit_glm(dd, arm)
        if (arm$lobo) {
          for (b in sort(unique(d$batch))) keep(fit_one(d[d$batch != b, ]), arm, cn, mdl, left_out = b)
        } else keep(fit_one(d), arm, cn, mdl)
      }
    }
  }
  do.call(rbind, lapply(out, function(x) { x[setdiff(cf_cols(out), names(x))] <- NA; x[cf_cols(out)] }))
}

cf_cols <- function(out) unique(unlist(lapply(out, names)))

cf_problem <- function(r) isTRUE(r$rhat > 1.01) || isTRUE(r$ndiv > 0)

# Fit, refit once under CF_REFIT if flagged (when settings$refit is TRUE), and mark the result.
cf_with_refit <- function(fit_fun, settings) {
  r <- fit_fun(settings)
  r$refit <- 0L
  if (isTRUE(settings$refit) && cf_problem(r)) {
    r <- fit_fun(modifyList(settings, CF_REFIT))
    r$refit <- 1L
  }
  r$problem <- as.integer(cf_problem(r))
  r
}

# ---------------------------------------------------------------- descriptives

cf_descriptives <- function(codes, pairs, spans) {
  pairs <- cf_prepare_pairs(pairs)
  spans <- cf_prepare_spans(spans)
  codes$class <- cf_q4(codes)
  res <- list()
  res$classes <- as.data.frame(table(coder = codes$coder, class = codes$class), stringsAsFactors = FALSE)
  sc <- spans[spans$rule == "C", ]
  res$span_status <- as.data.frame(table(coder = sc$coder, status = sc$status), stringsAsFactors = FALSE)
  res$linking_only <- aggregate(cbind(link_narrow = as.numeric(link_narrow), link_wide = as.numeric(link_wide)) ~ coder,
                                data = sc, FUN = sum)
  sc$class <- codes$class[match(paste(sc$coder, sc$item_id), paste(codes$coder, codes$item_id))]
  scd <- sc[sc$class %in% c("opposites", "context") & !is.na(sc$clause_words), ]
  res$span_length_by_class <- if (nrow(scd)) aggregate(cbind(clause_words, phrase_words) ~ coder + class, data = scd,
                                                       FUN = median) else NULL
  cp <- merge(codes, pairs[, c("item_id", "frame", "orig_label", "stratum", "doc")], by = "item_id")
  def <- cp[cp$class %in% c("opposites", "context"), ]
  res$class_by_construction <- as.data.frame(table(coder = def$coder, frame = def$frame, class = def$class))
  res$documents_of_opposites <- aggregate(doc ~ coder, data = def[def$class == "opposites", , drop = FALSE],
                                          FUN = function(x) length(unique(x)))
  # quintile-weighted share of "opposites" among antithesis pairs (balance-quintile strata,
  # equal-sized in the population by construction; DECISIONS 2026-10-23)
  aa <- def[def$orig_label == "adversative-antithesis", ]
  res$weighted_share <- do.call(rbind, lapply(split(aa, aa$coder), function(x) {
    nq <- table(x$stratum)
    w <- (1 / length(nq)) / (nq[x$stratum] / nrow(x))
    data.frame(coder = x$coder[1], n = nrow(x), raw_share = mean(x$class == "opposites"),
               weighted_share = sum(w * (x$class == "opposites")) / sum(w))
  }))
  cp$label_group <- ifelse(cp$orig_label == "adversative-antithesis", "antithesis", "other")
  res$q6_by_label <- as.data.frame(table(coder = cp$coder, label = cp$label_group, q6 = cp$classical_antithesis))
  res$rarer_class <- aggregate(conv ~ coder, data = transform(def, conv = class == "opposites"), FUN = sum)
  # WordNet flags against each coder's Q4 class (no balance, label or stratum involved)
  if (all(c("wn_terms", "wn_heads") %in% names(sc))) {
    w <- sc[!is.na(sc$class) & sc$class != "no opposition", ]
    w$wn_terms <- suppressWarnings(as.integer(w$wn_terms))
    w$wn_heads <- suppressWarnings(as.integer(w$wn_heads))
    w <- w[!is.na(w$wn_terms), ]
    res$wordnet_by_q4 <- if (nrow(w)) aggregate(cbind(n = 1, wn_terms, wn_heads) ~ coder + class, data = w, FUN = sum) else NULL
  }
  if ("wn_units" %in% names(pairs)) {
    u <- suppressWarnings(as.integer(pairs$wn_units))
    res$wordnet_units <- data.frame(pairs = sum(!is.na(u)), flagged = sum(u, na.rm = TRUE))
  }
  res
}
