import { Head, Link } from "@inertiajs/react"
import { Plus } from "lucide-react"
import { PageHeader } from "@/Components/admin/PageHeader"
import { Badge } from "@/Components/ui/badge/Badge"
import { Button } from "@/Components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/Components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/Components/ui/table"
import { useRoute } from "@/composables/useRoute"
import { BudgetLayout } from "@/Layouts/BudgetLayout"

const FUNDING_TOTALS = [
  ["pending", "Pending funding"],
  ["approved", "Approved funding"],
]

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

function RequestTable({
  requests,
  canReview = false,
  emptyMessage = "No requests have been submitted yet.",
}) {
  const route = useRoute()

  return (
    <div className="overflow-hidden rounded-lg border">
      <Table>
        <TableHeader className="bg-muted/50">
          <TableRow>
            <TableHead>Request</TableHead>
            <TableHead>Requester</TableHead>
            <TableHead>Amount</TableHead>
            <TableHead>Status</TableHead>
            <TableHead>Submitted</TableHead>
            <TableHead>Reviewer notes</TableHead>
            {canReview && <TableHead>Action</TableHead>}
          </TableRow>
        </TableHeader>
        <TableBody>
          {!requests.length ? (
            <TableRow>
              <TableCell colSpan={canReview ? 7 : 6} className="h-24 text-center text-muted-foreground">
                {emptyMessage}
              </TableCell>
            </TableRow>
          ) : (
            requests.map((request) => (
              <TableRow key={request.id}>
                <TableCell>
                  <Link
                    href={route("budget_request_detail", { request_id: request.id })}
                    className="font-medium underline-offset-4 hover:underline"
                  >
                    {request.project_name}
                  </Link>
                </TableCell>
                <TableCell>{request.requester}</TableCell>
                <TableCell>{request.requested_amount}</TableCell>
                <TableCell>
                  <Badge variant={STATUS_VARIANTS[request.status] ?? "outline"}>
                    {STATUS_LABELS[request.status] ?? request.status}
                  </Badge>
                </TableCell>
                <TableCell>{request.created_at?.slice(0, 10)}</TableCell>
                <TableCell className="max-w-xs whitespace-pre-wrap">
                  {request.decision_notes || "No reviewer notes yet."}
                </TableCell>
                {canReview && (
                  <TableCell>
                    {request.status === "pending" ? (
                      <Button variant="outline" size="sm" asChild>
                        <Link href={route("budget_request_detail", { request_id: request.id })}>
                          Review &amp; decide
                        </Link>
                      </Button>
                    ) : (
                      <span className="text-sm text-muted-foreground">Decision recorded</span>
                    )}
                  </TableCell>
                )}
              </TableRow>
            ))
          )}
        </TableBody>
      </Table>
    </div>
  )
}

export default function BudgetRequestsIndex({
  requests,
  request_sections: requestSections,
  can,
  totals,
  page_title: pageTitle,
  page_description: pageDescription,
}) {
  const route = useRoute()

  return (
    <>
      <Head title={pageTitle} />
      <PageHeader title={pageTitle} description={pageDescription}>
        {can.create && (
          <Button asChild>
            <Link href={route("budget_request_create")}>
              <Plus />
              New request
            </Link>
          </Button>
        )}
      </PageHeader>

      {totals && (
        <div className="grid gap-4 sm:grid-cols-2">
          {FUNDING_TOTALS.map(([key, label]) => (
            <Card key={key}>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium text-muted-foreground">{label}</CardTitle>
              </CardHeader>
              <CardContent className="text-xl font-semibold">{totals[key]}</CardContent>
            </Card>
          ))}
        </div>
      )}

      {requestSections ? (
        <div className="grid gap-8">
          {requestSections.map((section) => (
            <section key={section.title} className="grid gap-3">
              <h2 className="text-lg font-semibold">{section.title}</h2>
              <RequestTable
                requests={section.requests}
                canReview={can.review}
                emptyMessage={section.empty_message}
              />
            </section>
          ))}
        </div>
      ) : (
        <RequestTable requests={requests} />
      )}
    </>
  )
}

BudgetRequestsIndex.layout = (page) => <BudgetLayout>{page}</BudgetLayout>
