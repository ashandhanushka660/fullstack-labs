import { jobs } from "@/lib/jobs";

export async function GET(request, { params }) {
  const { id } = await params;
  const job = jobs.find((j) => j.id === Number(id));

  if (!job) {
    return Response.json(
      { error: "Job not found" },
      { status: 404 }
    );
  }

  return Response.json(job);
}

export async function DELETE(request, { params }) {
  const { id } = await params;
  const index = jobs.findIndex((j) => j.id === Number(id));

  if (index === -1) {
    return Response.json(
      { error: "Job not found" },
      { status: 404 }
    );
  }

  jobs.splice(index, 1);

  return new Response(null, { status: 204 });
}
