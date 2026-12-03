import { Head, useForm } from "@inertiajs/react"
import { BudgetRequestForm } from "@/Components/admin/BudgetRequestForm"
import { ErrorSummary } from "@/Components/admin/ErrorSummary"
import { PageHeader } from "@/Components/admin/PageHeader"
import { useRoute } from "@/composables/useRoute"
import { BudgetLayout } from "@/Layouts/BudgetLayout"

export default function BudgetRequestsCreate({ form: initialForm, errors = {} }) {
  const route = useRoute()
  const form = useForm(initialForm)

  return (
    <>
      <Head title="New budget request" />
      <PageHeader title="New budget request" description="Describe the amount and business need." />
      <ErrorSummary errors={errors} className="max-w-3xl" />
      <BudgetRequestForm
        data={form.data}
        setData={form.setData}
        errors={errors}
        processing={form.processing}
        onSubmit={() => form.post(route("budget_request_create"))}
        cancelHref={route("budget_requests")}
        submitLabel="Submit request"
      />
    </>
  )
}

BudgetRequestsCreate.layout = (page) => <BudgetLayout>{page}</BudgetLayout>
