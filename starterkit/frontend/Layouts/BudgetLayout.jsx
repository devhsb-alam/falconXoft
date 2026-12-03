import { Link, router, usePage } from "@inertiajs/react"
import { FlashMessages } from "@/Components/admin/FlashMessages"
import { Button } from "@/Components/ui/button"
import { useRoute } from "@/composables/useRoute"

export function BudgetLayout({ children }) {
  const route = useRoute()
  const { props } = usePage()

  return (
    <div className="min-h-screen bg-background">
      <header className="border-b">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-4">
          <Link href={route("budget_requests")} className="font-semibold tracking-tight">
            Budget Requests
          </Link>
          <div className="flex items-center gap-3">
            <span className="hidden text-sm text-muted-foreground sm:inline">
              {props.auth?.user?.username}
            </span>
            <Button variant="outline" size="sm" onClick={() => router.post(route("logout"))}>
              Sign out
            </Button>
          </div>
        </div>
      </header>
      <main className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-6">
        <FlashMessages messages={props.flash} />
        {children}
      </main>
    </div>
  )
}
