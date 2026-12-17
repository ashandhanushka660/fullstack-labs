export default async function JobDetailPage({ params }) {
    const { id } = await params;

    return (
        <div className="card">
            <h2>Job Details - ID: {id}</h2>

            <p>
                Full job specifications and application
                instructions for job #{id} will appear here.
            </p>
        </div>
    );
}
