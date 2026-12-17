import CompanyCard from "../components/CompanyCard";

const companies = [
    {
        id: 1,
        name: "ABC Tech",
        industry: "Software Engineering",
        city: "Colombo",
        employees: 250
    },
    {
        id: 2,
        name: "XYZ Soft",
        industry: "Quality Assurance",
        city: "Kandy",
        employees: 90
    },
    {
        id: 3,
        name: "Pixel Co",
        industry: "UI/UX Design",
        city: "Galle",
        employees: 45
    },
    {
        id: 4,
        name: "Cloud Ops",
        industry: "DevOps & Infrastructure",
        city: "Colombo",
        employees: 120
    },
    {
        id: 5,
        name: "Web Craft",
        industry: "E-Commerce Solutions",
        city: "Kurunegala",
        employees: 60
    }
];

export default function CompaniesPage() {
    return (
        <div>
            <h2>Partner Companies ({companies.length})</h2>

            {companies.map((company) => (
                <CompanyCard
                    key={company.id}
                    {...company}
                />
            ))}
        </div>
    );
}
