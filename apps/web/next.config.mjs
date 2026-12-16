const origin = process.env.API_ORIGIN || "http://127.0.0.1:8100";
if (process.env.VERCEL && !origin.startsWith("https://"))
  throw Error("Set API_ORIGIN to the Render HTTPS origin");
export default process.env.STATIC_DASHBOARD === "1"
  ? { output: "export", trailingSlash: true, devIndicators: false }
  : {
      devIndicators: false,
      async rewrites() {
        return [{ source: "/api/:path*", destination: origin + "/api/:path*" }];
      },
    };
