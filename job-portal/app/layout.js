import "./globals.css";
import Header from "./components/Header";
import Footer from "./components/Footer";

export const metadata = {
    title: "Job Portal",
    description: "Find your next job in Sri Lanka."
};

export default function RootLayout({ children }) {
    return (
        <html lang="en">
            <body>
                <Header />
                <main>{children}</main>
                <Footer />
            </body>
        </html>
    );
}
