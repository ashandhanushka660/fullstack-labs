import { jobs } from "@/lib/jobs";

export async function GET(request) {
  const city = request.nextUrl.searchParams.get("city");

  const filteredJobs = city
    ? jobs.filter(
        (j) => j.city.toLowerCase() === city.toLowerCase()
      )
    : jobs;

  return Response.json(filteredJobs);
}

export async function POST(request) {
  const { title, city, salary } = await request.json();

  const errors = {};

  if (!title || title.trim().length < 3) {
    errors.title = "Title must be at least 3 characters";
  }

  if (!(Number(salary) > 0)) {
    errors.salary = "Salary must be a positive number";
  }

  if (Object.keys(errors).length > 0) {
    return Response.json(
      { errors },
      { status: 400 }
    );
  }

  const job = {
    id: Date.now(),
    title: title.trim(),
    city: city || "Colombo",
    salary: Number(salary)
  };

  jobs.push(job);

  return Response.json(job, { status: 201 });
}
