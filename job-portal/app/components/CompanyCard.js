export default function CompanyCard({
    name,
    industry,
    city,
    employees
}) {
    return (
        <div className="card">
            <h3>{name}</h3>

            <p>
                <strong>Industry:</strong> {industry}
            </p>

            <p>
                <strong>Location:</strong> {city}
            </p>

            <p>
                <strong>Employees:</strong> {employees}
            </p>
        </div>
    );
}
