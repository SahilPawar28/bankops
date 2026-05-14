import { initializeApp } from "firebase/app";
import { getAuth } from "firebase/auth";
import { getFirestore } from "firebase/firestore";
import { getStorage } from "firebase/storage";

const firebaseConfig = {
  apiKey: "AIzaSyCWbv-3d9_VOJIVaqZSRNh6gOoT4ykmnrU",
  authDomain: "bankops-3327b.firebaseapp.com",
  projectId: "bankops-3327b",
  storageBucket: "bankops-3327b.firebasestorage.app",
  messagingSenderId: "661794856947",
  appId: "1:661794856947:web:5d830677741efe1d163c86",
};

const app = initializeApp(firebaseConfig);

export const auth = getAuth(app);
export const db = getFirestore(app);
export const storage = getStorage(app);
