import { Link } from "@inertiajs/react"
import { Loader2 } from "lucide-react"
import { Button } from "@/Components/ui/button"
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from "@/Components/ui/card"
import { Input } from "@/Components/ui/input"
import { Textarea } from "@/Components/ui/textarea"
import { FormField } from "@/Components/admin/FormField"

export function BudgetRequestForm({
  data,
  setData,
  errors = {},
  processing,
  onSubmit,
  cancelHref,
  submitLabel,
}) {
  const handleSubmit = (event) => {
    event.preventDefault()
    onSubmit()
  }

  return (
    <form onSubmit={handleSubmit} className="max-w-3xl">
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Request details</CardTitle>
        </CardHeader>
        <CardContent className="grid gap-6">
          <FormField label="Request title" htmlFor="project_name" error={errors.project_name?.[0]} required>
            <Input
              id="project_name"
              value={data.project_name}
              onChange={(event) => setData("project_name", event.target.value)}
              maxLength={160}
              required
            />
          </FormField>
          <FormField label="Requested amount" htmlFor="requested_amount" error={errors.requested_amount?.[0]} required>
            <Input
              id="requested_amount"
              type="number"
              min="0.01"
              step="0.01"
              value={data.requested_amount}
              onChange={(event) => setData("requested_amount", event.target.value)}
              required
            />
          </FormField>
          <FormField
            label="Business justification"
            htmlFor="justification"
            error={errors.justification?.[0]}
            required
          >
            <Textarea
              id="justification"
              value={data.justification}
              onChange={(event) => setData("justification", event.target.value)}
              maxLength={2000}
              required
            />
          </FormField>
        </CardContent>
        <CardFooter className="justify-end gap-2 border-t px-6 py-4">
          <Button variant="outline" asChild>
            <Link href={cancelHref}>Cancel</Link>
          </Button>
          <Button type="submit" disabled={processing}>
            {processing && <Loader2 className="animate-spin" />}
            {submitLabel}
          </Button>
        </CardFooter>
      </Card>
    </form>
  )
}
