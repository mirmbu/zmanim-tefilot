//מסך כניסה - דף נחיתה
import { useNavigate } from "react-router-dom";
import './landing.css';

export default function LandingPage(){

    const navigate = useNavigate()
    const login = () => {
        navigate("/admin")
    }

    return (
        <div className="landing">
            <img src="/logo.png" alt="" className="landing-logo" />
            <h1 className="landing-title">ברוכים הבאים</h1>
            <h3 className="landing-details">מערכת צג חכם של בית הכנסת המרכזי גבעת הפרסה</h3>
            <button className="landing-btn" onClick={login}>לכניסת גבאים</button>
        </div>
    )
}