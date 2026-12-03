import { Head, Link } from "@inertiajs/react"
import { ShieldAlert } from "lucide-react"
import { Button } from "@/Components/ui/button"
import { useRoute } from "@/composables/useRoute"

export default function Forbidden() {
  const route = useRoute()

  return (
    <main className="flex min-h-screen items-center justify-center bg-background px-4">
      <Head title="Access denied" />
      <div className="flex max-w-md flex-col items-center gap-4 text-center">
        <ShieldAlert className="h-10 w-10 text-muted-foreground" aria-hidden="true" />
        <div className="space-y-2">
          <h1 className="text-2xl font-semibold tracking-tight">Access denied</h1>
          <p className="text-sm text-muted-foreground">
            You do not have permission to view this page or perform this action.
          </p>
        </div>
        <Button asChild>
          <Link href={route("home")}>Return to home</Link>
        </Button>
      </div>
    </main>
  )
}
