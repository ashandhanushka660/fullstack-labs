const http = require("http");

const jobs = [
  {
    id: 1,
    title: "Web Developer",
    city: "Colombo",
    salary: 120000
  },
  {
    id: 2,
    title: "QA Engineer",
    city: "Kandy",
    salary: 95000
  }
];

const server = http.createServer((req, res) => {
  if (req.url === "/api/jobs" && req.method === "GET") {
    res.writeHead(200, {
      "Content-Type": "application/json"
    });

    res.end(JSON.stringify(jobs));
  } else {
    res.writeHead(404, {
      "Content-Type": "application/json"
    });

    res.end(JSON.stringify({
      error: "Endpoint not found"
    }));
  }
});

server.listen(4000, () => {
  console.log("Server running at http://localhost:4000");
});
