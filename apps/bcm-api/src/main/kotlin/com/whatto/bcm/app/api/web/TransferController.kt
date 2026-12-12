package com.whatto.bcm.app.api.web

import com.whatto.bcm.transfer.usecase.AcceptWithdrawal
import com.whatto.bcm.transfer.usecase.WithdrawalResult
import jakarta.servlet.http.HttpServletRequest
import org.springframework.http.HttpStatus
import org.springframework.http.MediaType
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RequestBody
import org.springframework.web.bind.annotation.ResponseStatus
import org.springframework.web.bind.annotation.RestController

/** 출금 접수 — openapi `POST /transactions/withdrawals`(transfer.md 1절). */
@RestController
class TransferController(private val acceptWithdrawal: AcceptWithdrawal) {
    @PostMapping("/transactions/withdrawals", consumes = [MediaType.APPLICATION_JSON_VALUE])
    @ResponseStatus(HttpStatus.ACCEPTED)
    fun withdraw(@RequestBody body: ByteArray?, request: HttpServletRequest): ApiBody<Accepted> {
        val result = acceptWithdrawal.accept(JsonObjectBody.readWithdrawal(body))
        return when (result) {
            is WithdrawalResult.Accepted -> ApiBody(Accepted(result.transferId), Meta(RequestIdFilter.of(request)))

            is WithdrawalResult.Invalid -> throw ApiException.validationFailed(result.problems)

            is WithdrawalResult.PrecisionExceeded -> throw ApiException.amountPrecisionExceeded(
                "amount",
                result.decimals,
            )

            WithdrawalResult.AssetNotSupported -> throw ApiException.transferAssetNotSupported()

            WithdrawalResult.SourceNotFound -> throw ApiException.withdrawalSourceNotFound()

            WithdrawalResult.InternalDestination -> throw ApiException.internalDestination()

            is WithdrawalResult.KeyReused -> throw ApiException.idempotencyKeyReused(result.transferId)

            WithdrawalResult.Halted -> throw ApiException.transfersHalted()
        }
    }

    /** openapi `TransferAcceptedBody.data`. */
    data class Accepted(val bcTxId: String)
}
