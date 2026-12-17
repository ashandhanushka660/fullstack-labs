import { users } from "@/lib/users";

export async function GET() {
  return Response.json(users);
}

export async function POST(request) {
  const { name, email, password } = await request.json();

  const errors = {};

  if (!name || name.trim().length < 2) {
    errors.name = "Name must be at least 2 characters";
  }

  if (!email || !email.includes("@")) {
    errors.email = "Please enter a valid email";
  } else if (
    users.some(
      (u) => u.email.toLowerCase() === email.toLowerCase()
    )
  ) {
    errors.email = "Email already registered";
  }

  if (!password || password.length < 6) {
    errors.password = "Password must be at least 6 characters";
  }

  if (Object.keys(errors).length > 0) {
    return Response.json({ errors }, { status: 400 });
  }

  const user = {
    id: Date.now(),
    name: name.trim(),
    email: email.toLowerCase()
  };

  users.push(user);

  return Response.json(user, { status: 201 });
}
