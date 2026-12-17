import Link from "next/link";

export default function Home() {
    return (
        <section className="hero">
            <h1>Welcome to Job Portal</h1>

            <p>
                Find your next job in Sri Lanka.
                Discover exciting career opportunities
                and connect with leading companies.
            </p>

            <Link href="/jobs">
                <button>Explore Jobs</button>
            </Link>
        </section>
    );
}
