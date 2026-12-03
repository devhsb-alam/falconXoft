import * as React from "react"
import { Head, Link, router, useForm } from "@inertiajs/react"
import { Pencil, Trash2 } from "lucide-react"
import { DeleteConfirmDialog } from "@/Components/admin/DeleteConfirmDialog"
import { ErrorSummary } from "@/Components/admin/ErrorSummary"
import { PageHeader } from "@/Components/admin/PageHeader"
import { Badge } from "@/Components/ui/badge/Badge"
import { Button } from "@/Components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/Components/ui/card"
import { FormField } from "@/Components/admin/FormField"
import { Textarea } from "@/Components/ui/textarea"
import { useRoute } from "@/composables/useRoute"
import { BudgetLayout } from "@/Layouts/BudgetLayout"

const STATUS_VARIANTS = {
  pending: "outline",
  approved: "secondary",
  rejected: "destructive",
}

const STATUS_LABELS = {
  pending: "Pending",
  approved: "Approved",
  rejected: "Rejected",
}

export default function BudgetRequestsShow({
  budget_request: request,
  can,
  errors = {},
  decision_form: initialDecisionForm,
}) {
  const route = useRoute()
  const decision = useForm(initialDecisionForm ?? { decision: "approve", decision_notes: "" })
  const [dialog, setDialog] = React.useState(null)
  const [processing, setProcessing] = React.useState(false)

  const confirmAction = () => {
    const action = dialog === "withdraw" ? "budget_request_withdraw" : "budget_request_delete"
    router.post(route(action, { request_id: request.id }), {}, {
      onStart: () => setProcessing(true),
      onFinish: () => {
        setProcessing(false)
        setDialog(null)
      },
    })
  }

  const submitDecision = (event) => {
    event.preventDefault()
    decision.post(route("budget_request_detail", { request_id: request.id }))
  }

  return (
    <>
      <Head title={request.project_name} />
      <PageHeader title={request.project_name} description="Budget request details.">
        <Button variant="outline" asChild>
          <Link href={route("budget_requests")}>All requests</Link>
        </Button>
        {can.edit && (
          <Button variant="outline" asChild>
            <Link href={route("budget_request_edit", { request_id: request.id })}>
              <Pencil />
              Edit
            </Link>
          </Button>
        )}
        {can.withdraw && (
          <Button variant="outline" className="text-destructive" onClick={() => setDialog("withdraw")}>
            <Trash2 />
            Withdraw
          </Button>
        )}
        {can.delete && (
          <Button variant="outline" className="text-destructive" onClick={() => setDialog("delete")}>
            <Trash2 />
            Delete permanently
          </Button>
        )}
      </PageHeader>

      <DeleteConfirmDialog
        open={dialog !== null}
        onOpenChange={(open) => !open && setDialog(null)}
        onConfirm={confirmAction}
        processing={processing}
        title={dialog === "withdraw" ? "Withdraw request" : "Delete request permanently"}
        description={
          dialog === "withdraw"
            ? "This pending request will be removed from the system."
            : "This request will be permanently removed from the system."
        }
      />

      <div className="grid gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(16rem,1fr)]">
        <Card>
          <CardHeader>
            <CardTitle>Request information</CardTitle>
          </CardHeader>
          <CardContent className="grid gap-5">
            <div>
              <p className="text-sm text-muted-foreground">Business justification</p>
              <p className="mt-1 whitespace-pre-wrap">{request.justification}</p>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <p className="text-sm text-muted-foreground">Requested amount</p>
                <p className="mt-1 font-medium">{request.requested_amount}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Status</p>
                <div className="mt-1">
                  <Badge variant={STATUS_VARIANTS[request.status] ?? "outline"}>
                    {STATUS_LABELS[request.status] ?? request.status}
                  </Badge>
                </div>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Submitted by</p>
                <p className="mt-1">{request.requester}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Submitted</p>
                <p className="mt-1">{request.created_at?.slice(0, 10)}</p>
              </div>
            </div>
            {request.decided_by && (
              <div className="grid gap-4 border-t pt-4 sm:grid-cols-2">
                <div>
                  <p className="text-sm text-muted-foreground">Reviewed by</p>
                  <p className="mt-1">{request.decided_by}</p>
                </div>
                <div>
                  <p className="text-sm text-muted-foreground">Review date</p>
                  <p className="mt-1">{request.decided_at?.slice(0, 10)}</p>
                </div>
                {request.decision_notes && (
                  <div className="sm:col-span-2">
                    <p className="text-sm text-muted-foreground">Reviewer feedback</p>
                    <p className="mt-1 whitespace-pre-wrap">{request.decision_notes}</p>
                  </div>
                )}
              </div>
            )}
          </CardContent>
        </Card>

        {can.decide && (
          <Card>
            <CardHeader>
              <CardTitle>Review request</CardTitle>
            </CardHeader>
            <CardContent>
              <ErrorSummary errors={errors} />
              <form onSubmit={submitDecision} className="grid gap-4">
                <div className="flex gap-2">
                  <Button
                    type="button"
                    variant={decision.data.decision === "approve" ? "default" : "outline"}
                    aria-pressed={decision.data.decision === "approve"}
                    onClick={() => decision.setData("decision", "approve")}
                  >
                    Approve
                  </Button>
                  <Button
                    type="button"
                    variant={decision.data.decision === "reject" ? "default" : "outline"}
                    aria-pressed={decision.data.decision === "reject"}
                    onClick={() => decision.setData("decision", "reject")}
                  >
                    Reject
                  </Button>
                </div>
                <FormField
                  label="Reviewer feedback"
                  htmlFor="decision_notes"
                  error={errors.decision_notes?.[0]}
                  required={decision.data.decision === "reject"}
                >
                  <Textarea
                    id="decision_notes"
                    maxLength={2000}
                    value={decision.data.decision_notes}
                    required={decision.data.decision === "reject"}
                    onChange={(event) => decision.setData("decision_notes", event.target.value)}
                  />
                </FormField>
                <Button type="submit" disabled={decision.processing}>
                  Submit review
                </Button>
              </form>
            </CardContent>
          </Card>
        )}
      </div>
    </>
  )
}

BudgetRequestsShow.layout = (page) => <BudgetLayout>{page}</BudgetLayout>
