# %% [markdown]
# # Step 5: Causal forests on the full sample (R, grf)
#
# Unit = stock × CPI release. Treatment W = standardized CPI surprise (continuous; +1 = one SD
# hotter than expected). Outcome Y = market-adjusted return in basis points. Moderators X =
# the 46 CPZ characteristics (ranks, end of the month before the release) and 9 macro-state
# variables. Forests are **clustered by release date**, so every tree samples whole dates and
# all stocks that share the same news stay together (Table A5 compares an unclustered forest).
#
# The forest estimates tau(x) = dE[Y | X = x, W] / dW: the return response, in bp per SD of
# surprise, of a stock with characteristics x. A negative tau means the stock is hurt by hot
# inflation news.
#
# Specifications (design changes after the pilot: day 0 and day 0..+1 both main; headline in
# parallel with core; macro state as forest input):
#
# | spec | surprise | outcome |
# |---|---|---|
# | core_d0 (main) | core | day 0 |
# | core_d01 | core | days 0..+1 |
# | head_d0 | headline | day 0 |
# | head_d01 | headline | days 0..+1 |
# | core_d0_beta, head_d0_beta | | beta-adjusted day 0 (robustness) |
# | core_d0_nocluster | core | day 0, unclustered forest (Table A5) |
#
# Outputs: per-spec summary tables in `results/forest/` and out-of-bag predictions / doubly
# robust scores in `data/forest/` (git-ignored, firm-level).

# %%
suppressMessages({library(grf); library(arrow); library(data.table)})
ROOT <- normalizePath(getwd()); while (!dir.exists(file.path(ROOT, ".git"))) ROOT <- dirname(ROOT)
DF <- file.path(ROOT, "data/forest"); RES <- file.path(ROOT, "results/forest")
TREES <- as.integer(Sys.getenv("CF_TREES", "2000"))
THREADS <- max(1, parallel::detectCores() - 2)
set.seed(20261214)

CHARS <- c("r2_1","r12_2","r12_7","r36_13","ST_REV","LT_Rev","Investment","NOA","DPI2A","NI",
           "PROF","ATO","CTO","FC2Y","OP","PM","RNA","ROA","ROE","SGA2S","D2A","AC","OA","OL","PCM",
           "A2ME","BEME","C","CF","CF2P","D2P","E2P","Q","S2P","Lev",
           "AT","Beta","IdioVol","LME","LTurnover","MktBeta","Rel2High","Resid_Var","Spread","SUV","Variance")
MACRO <- c("infl_yoy","hi_infl","tight","fedfunds","vix","recession","tms","dfy","dp")
p <- as.data.table(read_parquet(file.path(DF, "panel.parquet")))
p[, cl := as.integer(factor(cpi_date))]
X <- as.matrix(p[, c(CHARS, MACRO), with = FALSE])
cat("N =", nrow(p), " releases =", uniqueN(p$cpi_date), " X columns =", ncol(X), " trees =", TREES, "\n")

# %% [markdown]
# ## Covariates for the best linear projection (Table 9), in original units
# Raw characteristics are winsorized at the 1st/99th percentile within each release. FF12
# dummies use "Other" as the omitted group. Implied equity duration and floating-rate debt share
# are not available in this data and are left out.

# %%
wins <- function(x) { q <- quantile(x, c(.01, .99), na.rm = TRUE); pmin(pmax(x, q[1]), q[2]) }
raw <- c("LME_raw","BEME_raw","Lev_raw","D2P_raw","MktBeta_raw","IdioVol_raw","PCM_raw")
for (v in raw) p[, (v) := wins(get(v)), by = cpi_date]
p[, logME := log(LME_raw)]
for (k in setdiff(sort(unique(p$ff12)), "Other")) p[, (paste0("ff_", k)) := as.numeric(ff12 == k)]
BLP_VARS <- c("logME","BEME_raw","Lev_raw","D2P_raw","MktBeta_raw","IdioVol_raw","PCM_raw",
              grep("^ff_", names(p), value = TRUE), "hi_infl","tight","vix","recession","abs_z")
blp_ok <- complete.cases(p[, setdiff(BLP_VARS, "abs_z"), with = FALSE])
cat("BLP sample:", sum(blp_ok), "of", nrow(p), "\n")

# %% [markdown]
# ## Fit one specification

# %%
run_spec <- function(name, yvar, zvar, clustered = TRUE) {
  t0 <- Sys.time()
  Y <- p[[yvar]] * 1e4; W <- p[[zvar]]; ok <- !is.na(Y)
  args <- list(X = X[ok, ], Y = Y[ok], W = W[ok], num.trees = TREES, num.threads = THREADS, seed = 20261214)
  if (clustered) args$clusters <- p$cl[ok] else {
    # The surprise is constant within a date, so an unclustered nuisance forest memorizes it
    # (W - W.hat = 0) and no effect can be estimated. This comparison therefore keeps the clustered
    # nuisance estimates of core_d0 and drops clustering only in the causal trees.
    stopifnot(yvar == "x_d0", zvar == "core_z")
    nu <- as.data.table(read_parquet(file.path(DF, "cf_core_d0.parquet")))
    stopifnot(nrow(nu) == sum(ok), all(nu$permno == p$permno[ok]), all(nu$cpi_date == p$cpi_date[ok]))
    args$Y.hat <- nu$Y.hat; args$W.hat <- nu$W.hat
  }
  f <- do.call(causal_forest, args)
  tau <- predict(f)$predictions
  # Debiasing weights for a continuous treatment, (W - W.hat) / Var(W | X), estimated once and
  # reused by the scores, the average effect and the BLP (grf would refit them on every call).
  vf <- regression_forest(X[ok, ], (W[ok] - f$W.hat)^2, clusters = p$cl[ok], num.trees = 500,
                          num.threads = THREADS, seed = 7)
  dbw <- (W[ok] - f$W.hat) / predict(vf)$predictions
  dr <- get_scores(f, debiasing.weights = dbw)
  ate <- average_treatment_effect(f, debiasing.weights = dbw)
  cal <- test_calibration(f)
  vi <- variable_importance(f)
  vi <- data.table(var = colnames(X), importance = as.numeric(vi))[order(-importance)]
  A <- as.matrix(p[ok][, abs_z := abs(get(zvar))][, BLP_VARS, with = FALSE])
  blp <- best_linear_projection(f, A, subset = which(blp_ok[ok]), debiasing.weights = dbw)
  # A6, forest part: BLP on the BEME rank, without and with regime terms
  Ab <- as.matrix(p[ok, .(BEME)]); blp_b0 <- best_linear_projection(f, Ab, debiasing.weights = dbw)
  Ab2 <- as.matrix(p[ok, .(BEME, hi_infl, tight, BEME_x_hi = BEME * hi_infl)]); blp_b1 <- best_linear_projection(f, Ab2, debiasing.weights = dbw)
  # RATE on the forest's own OOB ranking (in-sample check; held-out version is in step 6).
  # Priority = predicted loss (-tau); scores are negated so a positive AUTOC means the ranking works.
  rate <- rank_average_treatment_effect.fit(-dr, -tau, clusters = if (clustered) p$cl[ok] else NULL)
  out <- list(name = name, y = yvar, z = zvar, clustered = clustered, n = sum(ok),
              ate = ate, cal = cal, vi = vi, blp = blp, blp_b0 = blp_b0, blp_b1 = blp_b1, rate = rate,
              tau_sd = sd(tau), tau_q = quantile(tau, c(0, .01, .1, .25, .5, .75, .9, .99, 1)),
              minutes = as.numeric(difftime(Sys.time(), t0, units = "mins")))
  write_parquet(data.table(permno = p$permno[ok], cpi_date = p$cpi_date[ok], tau = tau, dr = dr,
                           Y.hat = f$Y.hat, W.hat = f$W.hat), file.path(DF, paste0("cf_", name, ".parquet")))
  saveRDS(out[setdiff(names(out), character())], file.path(RES, paste0("cf_", name, ".rds")))
  cat(sprintf("\n=== %s: ATE %.2f (%.2f) bp/SD | tau SD %.2f | calibration mean %.2f (%.2f), diff %.2f (%.2f) | in-sample AUTOC %.2f (%.2f) | %.1f min\n",
              name, ate[1], ate[2], sd(tau), cal[1, 1], cal[1, 2], cal[2, 1], cal[2, 2],
              rate$estimate, rate$std.err, out$minutes))
  out
}

# %%
SPECS <- list(
  list("core_d0", "x_d0", "core_z", TRUE),
  list("core_d01", "x_d01", "core_z", TRUE),
  list("head_d0", "x_d0", "head_z", TRUE),
  list("head_d01", "x_d01", "head_z", TRUE),
  list("core_d0_beta", "b_d0", "core_z", TRUE),
  list("head_d0_beta", "b_d0", "head_z", TRUE),
  list("core_d0_nocluster", "x_d0", "core_z", FALSE))
only <- Sys.getenv("CF_ONLY", "")  # for quick tests, e.g. CF_ONLY=core_d0
if (nzchar(only)) SPECS <- Filter(function(s) s[[1]] %in% strsplit(only, ",")[[1]], SPECS)
fits <- list()
for (s in SPECS) {  # resumable: a spec already fitted (rds + predictions saved) is loaded, not refitted
  f_rds <- file.path(RES, paste0("cf_", s[[1]], ".rds"))
  if (file.exists(f_rds) && file.exists(file.path(DF, paste0("cf_", s[[1]], ".parquet")))) {
    fits[[s[[1]]]] <- readRDS(f_rds); cat("loaded saved fit:", s[[1]], "\n")
  } else fits[[s[[1]]]] <- do.call(run_spec, unname(s))
}

# %% [markdown]
# ## Summary across specifications: average effect, calibration (Table A3), spread of tau

# %%
summ <- rbindlist(lapply(fits, function(o) data.table(
  spec = o$name, n = o$n, ate = o$ate[1], ate_se = o$ate[2], tau_sd = o$tau_sd,
  tau_p01 = o$tau_q[2], tau_p99 = o$tau_q[8], tau_min = o$tau_q[1], tau_max = o$tau_q[9],
  cal_mean = o$cal[1, 1], cal_mean_se = o$cal[1, 2], cal_diff = o$cal[2, 1], cal_diff_se = o$cal[2, 2],
  autoc_oob = o$rate$estimate, autoc_oob_se = o$rate$std.err, minutes = o$minutes)))
fwrite(summ, file.path(RES, "cf_summary.csv")); print(summ, digits = 3)

# %% [markdown]
# ## Variable importance (top 15, main specification and day 0..+1)

# %%
vi <- rbindlist(lapply(fits, function(o) o$vi[, .(spec = o$name, var, importance, rank = seq_len(.N))]))
fwrite(vi, file.path(RES, "cf_variable_importance.csv"))
print(dcast(vi[rank <= 15], rank ~ spec, value.var = "var"))

# %% [markdown]
# ## Best linear projection (Table 9), main specifications

# %%
blp <- rbindlist(lapply(fits, function(o) { b <- o$blp
  data.table(spec = o$name, term = rownames(b), est = b[, 1], se = b[, 2], p = b[, 4]) }))
fwrite(blp, file.path(RES, "cf_blp.csv"))
print(dcast(blp[spec %in% c("core_d0","core_d01","head_d0","head_d01")], term ~ spec,
            value.var = "est", fun.aggregate = function(x) round(x, 2)))
print(blp[spec == "core_d0"], digits = 3)

# %% [markdown]
# ## Table A6 (forest part): BLP on the B/M rank without and with regime terms

# %%
a6 <- rbindlist(lapply(fits, function(o) rbind(
  data.table(spec = o$name, model = "without", term = rownames(o$blp_b0), est = o$blp_b0[, 1], se = o$blp_b0[, 2]),
  data.table(spec = o$name, model = "with", term = rownames(o$blp_b1), est = o$blp_b1[, 1], se = o$blp_b1[, 2]))))
fwrite(a6, file.path(RES, "cf_A6_blp_beme.csv")); print(a6[term != "(Intercept)" & spec %in% c("core_d0","head_d0")], digits = 3)
