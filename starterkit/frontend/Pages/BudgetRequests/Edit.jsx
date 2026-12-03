import { Head, useForm } from "@inertiajs/react"
import { BudgetRequestForm } from "@/Components/admin/BudgetRequestForm"
import { ErrorSummary } from "@/Components/admin/ErrorSummary"
import { PageHeader } from "@/Components/admin/PageHeader"
import { useRoute } from "@/composables/useRoute"
import { BudgetLayout } from "@/Layouts/BudgetLayout"

export default function BudgetRequestsEdit({ budget_request: budgetRequest, form: initialForm, errors = {} }) {
  const route = useRoute()
  const form = useForm(initialForm)

  return (
    <>
      <Head title={`Edit ${budgetRequest.project_name}`} />
      <PageHeader title="Edit budget request" description={budgetRequest.project_name} />
      <ErrorSummary errors={errors} className="max-w-3xl" />
      <BudgetRequestForm
        data={form.data}
        setData={form.setData}
        errors={errors}
        processing={form.processing}
        onSubmit={() =>
          form.post(route("budget_request_edit", { request_id: budgetRequest.id }))
        }
        cancelHref={route("budget_request_detail", { request_id: budgetRequest.id })}
        submitLabel="Save changes"
      />
    </>
  )
}

BudgetRequestsEdit.layout = (page) => <BudgetLayout>{page}</BudgetLayout>
