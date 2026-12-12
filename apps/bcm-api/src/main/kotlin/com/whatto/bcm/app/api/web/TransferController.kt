package com.whatto.bcm.app.api.web

import com.whatto.bcm.common.usecase.FieldProblem
import com.whatto.bcm.transfer.usecase.AcceptInternalTransfer
import com.whatto.bcm.transfer.usecase.AcceptWithdrawal
import com.whatto.bcm.transfer.usecase.FindTransfers
import com.whatto.bcm.transfer.usecase.InternalTransferResult
import com.whatto.bcm.transfer.usecase.TransferLegView
import com.whatto.bcm.transfer.usecase.TransferListLookup
import com.whatto.bcm.transfer.usecase.TransferLookup
import com.whatto.bcm.transfer.usecase.TransferView
import com.whatto.bcm.transfer.usecase.WithdrawalResult
import jakarta.servlet.http.HttpServletRequest
import org.springframework.http.HttpStatus
import org.springframework.http.MediaType
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.PathVariable
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RequestBody
import org.springframework.web.bind.annotation.ResponseStatus
import org.springframework.web.bind.annotation.RestController

/** 출금·내부 이동 접수와 송금 조회 — openapi 출금·내부 이동·송금 조회(transfer.md 1·2·9절). */
@RestController
class TransferController(
    private val acceptWithdrawal: AcceptWithdrawal,
    private val acceptInternalTransfer: AcceptInternalTransfer,
    private val findTransfers: FindTransfers,
) {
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

    @PostMapping("/transactions/internal-transfers", consumes = [MediaType.APPLICATION_JSON_VALUE])
    @ResponseStatus(HttpStatus.ACCEPTED)
    fun moveInternally(@RequestBody body: ByteArray?, request: HttpServletRequest): ApiBody<InternalAccepted> {
        val transfer = JsonObjectBody.readInternalTransfer(body)
        return when (val result = acceptInternalTransfer.accept(transfer)) {
            is InternalTransferResult.Accepted ->
                ApiBody(InternalAccepted(transfer.externalTxId, result.transferId), Meta(RequestIdFilter.of(request)))

            is InternalTransferResult.Invalid -> throw ApiException.validationFailed(result.problems)

            is InternalTransferResult.AssetNotSupported -> throw ApiException.assetNotSupported(result.indexes)

            is InternalTransferResult.PrecisionExceeded -> throw ApiException.legsAmountPrecisionExceeded(result.items)

            is InternalTransferResult.SourceNotFound -> throw ApiException.internalSourceNotFound(result.index)

            is InternalTransferResult.SameAccount -> throw ApiException.sameAccount(result.index)

            is InternalTransferResult.DestinationNotFound -> throw ApiException.destinationNotFound(result.index)

            is InternalTransferResult.KeyReused -> throw ApiException.idempotencyKeyReused(result.transferId)

            InternalTransferResult.Halted -> throw ApiException.transfersHalted()

            InternalTransferResult.Unsupported -> throw ApiException.unsupportedOperation()
        }
    }

    @GetMapping("/transactions/external/{externalTxId}")
    fun byKey(@PathVariable externalTxId: String, request: HttpServletRequest): ApiBody<TransferJson> =
        when (val result = findTransfers.byKey(externalTxId)) {
            is TransferLookup.Found -> ApiBody(TransferJson.of(result.transfer), Meta(RequestIdFilter.of(request)))
            is TransferLookup.Invalid -> throw ApiException.validationFailed(result.problems)
            TransferLookup.NotFound -> throw ApiException.transferNotFound()
        }

    // 같은 이름이 둘이면 하나로 잇지 않고 400
    @GetMapping("/transactions")
    fun byTid(request: HttpServletRequest): ListBody<TransferJson> {
        val values = request.getParameterValues(TID)
        if (values == null || values.size != 1) {
            val reason = if (values == null) "required" else "must be given once"
            throw ApiException.validationFailed(listOf(FieldProblem(TID, reason)))
        }
        return when (val result = findTransfers.byTid(values.single())) {
            is TransferListLookup.Found ->
                ListBody(result.transfers.map(TransferJson::of), Meta(RequestIdFilter.of(request)))

            is TransferListLookup.Invalid -> throw ApiException.validationFailed(result.problems)
        }
    }

    /** openapi `TransferAcceptedBody.data`. */
    data class Accepted(val bcTxId: String)

    /** openapi `InternalTransfersAcceptedBody.data`. */
    data class InternalAccepted(val externalTxId: String, val bcTxId: String)

    /** openapi `TransferList`. */
    data class ListBody<T>(val data: List<T>, val meta: Meta)

    /** openapi `Transfer` — 시각은 UTC 밀리초 글. */
    data class TransferJson(
        val bcTxId: String,
        val type: String,
        val status: String,
        val failureReason: String?,
        val createdAt: String,
        val statusChangedAt: String,
        val externalTxId: String,
        val tid: String,
        val network: String,
        val legs: List<TransferLegView>,
        val txHash: String?,
        val replacedTxHashes: List<String>,
    ) {
        companion object {
            fun of(v: TransferView) = TransferJson(
                v.bcTxId,
                v.type,
                v.status,
                v.failureReason,
                ApiTime.format(v.createdAt),
                ApiTime.format(v.statusChangedAt),
                v.externalTxId,
                v.tid,
                v.network,
                v.legs,
                v.txHash,
                v.replacedTxHashes,
            )
        }
    }

    private companion object {
        const val TID = "tid"
    }
}
