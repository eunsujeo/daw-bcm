package com.whatto.bcm.common.usecase

/** 400 `VALIDATION_FAILED`의 `details` 한 줄. */
data class FieldProblem(val field: String, val reason: String)
