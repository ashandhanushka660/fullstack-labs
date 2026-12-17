import Link from "next/link";

export default function Header() {
    const appName = process.env.NEXT_PUBLIC_APP_NAME || "Job Portal";

    return (
        <header className="header">
            <strong>{appName}</strong>

            <nav>
                <Link href="/">Home</Link>
                <Link href="/jobs">Jobs</Link>
                <Link href="/jobs/search">Search</Link>
                <Link href="/post-job">Post Job</Link>
                <Link href="/register">Register</Link>
                <Link href="/users">Employers</Link>
                <Link href="/companies">Companies</Link>
                <Link href="/todos">To-Do</Link>
                <Link href="/about">About</Link>
            </nav>
        </header>
    );
}
